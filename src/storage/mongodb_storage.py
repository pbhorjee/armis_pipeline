"""
MongoDB storage implementation for host data
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.collection import Collection
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from ..data_models.host import UnifiedHost, DeduplicationResult


class MongoDBStorage:
    """MongoDB storage handler for host data pipeline"""
    
    def __init__(self, connection_string: str = "mongodb://localhost:27017/", 
                 database_name: str = "armis_pipeline") -> None:
        """
        Initialize MongoDB connection
        
        Args:
            connection_string: MongoDB connection string
            database_name: Name of the database to use
        """
        self.connection_string = connection_string
        self.database_name = database_name
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None
        self.logger = logging.getLogger(__name__)
        
        # Collection names
        self.raw_hosts_collection = "raw_hosts"
        self.normalized_hosts_collection = "normalized_hosts"
        self.deduplicated_hosts_collection = "deduplicated_hosts"
        self.pipeline_runs_collection = "pipeline_runs"
        
        self._connect()
    
    def _connect(self) -> None:
        """Establish connection to MongoDB"""
        try:
            self.client = MongoClient(self.connection_string, serverSelectionTimeoutMS=5000)
            # Test the connection
            if self.client is None:
                raise ConnectionFailure("Failed to create MongoDB client")
            self.client.admin.command('ping')
            self.db = self.client[self.database_name]
            self.logger.info(f"Successfully connected to MongoDB database: {self.database_name}")
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            self.logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def store_raw_hosts(self, vendor: str, hosts_data: List[Dict[str, Any]]) -> int:
        """
        Store raw host data from vendors
        
        Args:
            vendor: Vendor name (qualys/crowdstrike/tenable)
            hosts_data: List of raw host data
            
        Returns:
            Number of hosts stored
        """
        if not hosts_data:
            return 0
            
        # Add metadata
        documents = []
        for host_data in hosts_data:
            doc = {
                "vendor": vendor,
                "raw_data": host_data,
                "ingested_at": datetime.utcnow(),
                "pipeline_run_id": self._get_current_run_id()
            }
            documents.append(doc)
        
        if self.db is None:
            raise RuntimeError("Database connection not established")
        result = self.db[self.raw_hosts_collection].insert_many(documents)
        self.logger.info(f"Stored {len(result.inserted_ids)} raw hosts from {vendor}")
        return len(result.inserted_ids)
    
    def store_normalized_hosts(self, hosts: List[UnifiedHost]) -> int:
        """
        Store normalized host data
        
        Args:
            hosts: List of normalized hosts
            
        Returns:
            Number of hosts stored
        """
        if not hosts:
            return 0
            
        # Convert Pydantic models to dictionaries
        documents = []
        for host in hosts:
            doc = host.dict()
            doc["normalized_at"] = datetime.utcnow()
            doc["pipeline_run_id"] = self._get_current_run_id()
            documents.append(doc)
        
        if self.db is None:
            raise RuntimeError("Database connection not established")
        result = self.db[self.normalized_hosts_collection].insert_many(documents)
        self.logger.info(f"Stored {len(result.inserted_ids)} normalized hosts")
        return len(result.inserted_ids)
    
    def store_deduplicated_hosts(self, hosts: List[UnifiedHost], 
                                deduplication_stats: Dict[str, Any]) -> int:
        """
        Store deduplicated host data
        
        Args:
            hosts: List of deduplicated hosts
            deduplication_stats: Statistics from deduplication process
            
        Returns:
            Number of hosts stored
        """
        if not hosts:
            return 0
            
        if self.db is None:
            raise RuntimeError("Database connection not established")
            
        # Clear previous deduplicated hosts
        self.db[self.deduplicated_hosts_collection].delete_many({})
        
        # Convert Pydantic models to dictionaries
        documents = []
        for host in hosts:
            doc = host.dict()
            doc["deduplicated_at"] = datetime.utcnow()
            doc["pipeline_run_id"] = self._get_current_run_id()
            documents.append(doc)
        
        result = self.db[self.deduplicated_hosts_collection].insert_many(documents)
        
        # Store deduplication metadata
        metadata = {
            "deduplication_stats": deduplication_stats,
            "total_hosts": len(hosts),
            "deduplicated_at": datetime.utcnow(),
            "pipeline_run_id": self._get_current_run_id()
        }
        self.db[self.pipeline_runs_collection].insert_one(metadata)
        
        self.logger.info(f"Stored {len(result.inserted_ids)} deduplicated hosts")
        return len(result.inserted_ids)
    
    def get_deduplicated_hosts(self, limit: Optional[int] = None) -> List[UnifiedHost]:
        """
        Retrieve deduplicated hosts from database
        
        Args:
            limit: Maximum number of hosts to retrieve
            
        Returns:
            List of UnifiedHost objects
        """
        if self.db is None:
            raise RuntimeError("Database connection not established")
            
        query: Dict[str, Any] = {}
        cursor = self.db[self.deduplicated_hosts_collection].find(query)
        
        if limit:
            cursor = cursor.limit(limit)
        
        hosts = []
        for doc in cursor:
            # Remove MongoDB-specific fields
            doc.pop('_id', None)
            doc.pop('deduplicated_at', None)
            doc.pop('pipeline_run_id', None)
            
            # Convert datetime strings back to datetime objects
            if 'first_seen' in doc and isinstance(doc['first_seen'], str):
                doc['first_seen'] = datetime.fromisoformat(doc['first_seen'])
            if 'last_seen' in doc and isinstance(doc['last_seen'], str):
                doc['last_seen'] = datetime.fromisoformat(doc['last_seen'])
            
            hosts.append(UnifiedHost(**doc))
        
        return hosts
    
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """
        Get pipeline statistics from database
        
        Returns:
            Dictionary with pipeline statistics
        """
        if self.db is None:
            raise RuntimeError("Database connection not established")
            
        stats = {}
        
        # Count documents in each collection
        stats['raw_hosts_count'] = self.db[self.raw_hosts_collection].count_documents({})
        stats['normalized_hosts_count'] = self.db[self.normalized_hosts_collection].count_documents({})
        stats['deduplicated_hosts_count'] = self.db[self.deduplicated_hosts_collection].count_documents({})
        
        # Get latest deduplication stats
        latest_run = self.db[self.pipeline_runs_collection].find_one(
            {}, sort=[("deduplicated_at", -1)]
        )
        if latest_run:
            stats['latest_deduplication_stats'] = latest_run.get('deduplication_stats', {})
            stats['latest_run_at'] = latest_run.get('deduplicated_at')
        
        return stats
    
    def get_historical_pipeline_runs(self, days_back: int = 30) -> List[Dict[str, Any]]:
        """
        Get historical pipeline run data for time-series analysis
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            List of pipeline run data with timestamps
        """
        if self.db is None:
            raise RuntimeError("Database connection not established")
        
        # Calculate date range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days_back)
        
        # Query pipeline runs within date range
        cursor = self.db[self.pipeline_runs_collection].find({
            "deduplicated_at": {"$gte": start_date, "$lte": end_date}
        }).sort("deduplicated_at", 1)
        
        historical_data = []
        for run in cursor:
            # Get host data for this run
            run_id = run.get('pipeline_run_id')
            if run_id:
                # Get normalized hosts for this run
                normalized_hosts = list(self.db[self.normalized_hosts_collection].find({
                    "pipeline_run_id": run_id
                }))
                
                # Calculate statistics for this run
                run_stats = self._calculate_run_statistics(normalized_hosts)
                run_stats['date'] = run.get('deduplicated_at')
                run_stats['run_id'] = run_id
                run_stats['deduplication_stats'] = run.get('deduplication_stats', {})
                
                historical_data.append(run_stats)
        
        return historical_data
    
    def get_hosts_by_date_range(self, start_date: datetime, end_date: datetime) -> List[UnifiedHost]:
        """
        Get hosts within a specific date range
        
        Args:
            start_date: Start date for query
            end_date: End date for query
            
        Returns:
            List of UnifiedHost objects
        """
        if self.db is None:
            raise RuntimeError("Database connection not established")
        
        # Query deduplicated hosts within date range
        cursor = self.db[self.deduplicated_hosts_collection].find({
            "deduplicated_at": {"$gte": start_date, "$lte": end_date}
        }).sort("deduplicated_at", -1)
        
        hosts = []
        for doc in cursor:
            # Remove MongoDB-specific fields
            doc.pop('_id', None)
            doc.pop('deduplicated_at', None)
            doc.pop('pipeline_run_id', None)
            
            # Convert datetime strings back to datetime objects
            if 'first_seen' in doc and isinstance(doc['first_seen'], str):
                doc['first_seen'] = datetime.fromisoformat(doc['first_seen'])
            if 'last_seen' in doc and isinstance(doc['last_seen'], str):
                doc['last_seen'] = datetime.fromisoformat(doc['last_seen'])
            
            hosts.append(UnifiedHost(**doc))
        
        return hosts
    
    def get_hosts_by_pipeline_run(self, run_id: str) -> List[UnifiedHost]:
        """
        Get hosts from a specific pipeline run
        
        Args:
            run_id: Pipeline run ID
            
        Returns:
            List of UnifiedHost objects
        """
        if self.db is None:
            raise RuntimeError("Database connection not established")
        
        # Query deduplicated hosts for specific run
        cursor = self.db[self.deduplicated_hosts_collection].find({
            "pipeline_run_id": run_id
        })
        
        hosts = []
        for doc in cursor:
            # Remove MongoDB-specific fields
            doc.pop('_id', None)
            doc.pop('deduplicated_at', None)
            doc.pop('pipeline_run_id', None)
            
            # Convert datetime strings back to datetime objects
            if 'first_seen' in doc and isinstance(doc['first_seen'], str):
                doc['first_seen'] = datetime.fromisoformat(doc['first_seen'])
            if 'last_seen' in doc and isinstance(doc['last_seen'], str):
                doc['last_seen'] = datetime.fromisoformat(doc['last_seen'])
            
            hosts.append(UnifiedHost(**doc))
        
        return hosts
    
    def get_timeseries_data(self, days_back: int = 30) -> List[Dict[str, Any]]:
        """
        Get formatted time-series data for visualization
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            List of formatted data points for time-series charts
        """
        historical_runs = self.get_historical_pipeline_runs(days_back)
        
        timeseries_data = []
        for run in historical_runs:
            data_point = {
                'date': run['date'],
                'total_hosts': run.get('total_hosts', 0),
                'os_distribution': run.get('os_distribution', {}),
                'vendor_distribution': run.get('vendor_distribution', {}),
                'cloud_provider_distribution': run.get('cloud_provider_distribution', {}),
                'deduplication_rate': run.get('deduplication_rate', 0),
                'qualys_hosts': run.get('qualys_hosts', 0),
                'crowdstrike_hosts': run.get('crowdstrike_hosts', 0),
                'tenable_hosts': run.get('tenable_hosts', 0)
            }
            timeseries_data.append(data_point)
        
        return timeseries_data
    
    def _calculate_run_statistics(self, normalized_hosts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate statistics for a set of normalized hosts
        
        Args:
            normalized_hosts: List of normalized host documents
            
        Returns:
            Dictionary with calculated statistics
        """
        if not normalized_hosts:
            return {
                'total_hosts': 0,
                'os_distribution': {},
                'vendor_distribution': {},
                'cloud_provider_distribution': {},
                'deduplication_rate': 0,
                'qualys_hosts': 0,
                'crowdstrike_hosts': 0,
                'tenable_hosts': 0
            }
        
        # Initialize counters
        os_counts = {}
        vendor_counts = {}
        cloud_counts = {}
        qualys_count = 0
        crowdstrike_count = 0
        tenable_count = 0
        
        for host_doc in normalized_hosts:
            host_data = host_doc.get('raw_data', {})
            
            # OS distribution
            os_name = host_data.get('os_name') or "Unknown"
            os_counts[os_name] = os_counts.get(os_name, 0) + 1
            
            # Vendor distribution
            vendor = host_data.get('vendor') or "Unknown"
            vendor_counts[vendor] = vendor_counts.get(vendor, 0) + 1
            
            # Cloud provider distribution
            provider = host_data.get('cloud_provider') or "On-Premise"
            cloud_counts[provider] = cloud_counts.get(provider, 0) + 1
            
            # Vendor-specific counts
            if 'qualys' in vendor.lower():
                qualys_count += 1
            if 'crowdstrike' in vendor.lower():
                crowdstrike_count += 1
            if 'tenable' in vendor.lower():
                tenable_count += 1
        
        total_hosts = len(normalized_hosts)
        
        return {
            'total_hosts': total_hosts,
            'os_distribution': os_counts,
            'vendor_distribution': vendor_counts,
            'cloud_provider_distribution': cloud_counts,
            'deduplication_rate': 0,  # Will be calculated from deduplication stats
            'qualys_hosts': qualys_count,
            'crowdstrike_hosts': crowdstrike_count,
            'tenable_hosts': tenable_count
        }
    
    def _get_current_run_id(self) -> str:
        """Generate a unique run ID for the current pipeline execution"""
        return datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    
    def close(self) -> None:
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            self.logger.info("MongoDB connection closed")
    
    def __enter__(self) -> "MongoDBStorage":
        return self
    
    def __exit__(self, exc_type: Optional[type], exc_val: Optional[Exception], exc_tb: Optional[Any]) -> None:
        self.close() 