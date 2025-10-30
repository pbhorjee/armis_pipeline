"""
Main data pipeline orchestrating the entire host data processing workflow
"""

import logging
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from ..api_clients import QualysClient, CrowdStrikeClient, TenableClient
from ..api_clients.errors import APIValidationError, APIParameterError
from ..normalization import QualysNormalizer, CrowdStrikeNormalizer, TenableNormalizer
from ..deduplication import HostDeduplicator
from ..visualization import ChartGenerator
from ..storage import MongoDBStorage
from ..data_models.host import UnifiedHost


class DataPipeline:
    """Main data pipeline orchestrating the entire workflow"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Initialize components

        # Qualys API client
        self.qualys_client = QualysClient(
            base_url=config["api"]["qualys"]["base_url"],
            token=config["api"]["qualys"]["token"],
            timeout=config["api"]["qualys"]["timeout"],
            retry_attempts=config["api"]["qualys"]["retry_attempts"]
        )
        
        # CrowdStrike API client
        self.crowdstrike_client = CrowdStrikeClient(
            base_url=config["api"]["crowdstrike"]["base_url"],
            token=config["api"]["crowdstrike"]["token"],
            timeout=config["api"]["crowdstrike"]["timeout"],
            retry_attempts=config["api"]["crowdstrike"]["retry_attempts"]
        )

        # Tenable API client
        self.tenable_client = TenableClient(
            base_url=config["api"]["tenable"]["base_url"],
            token=config["api"]["tenable"]["token"],
            timeout=config["api"]["tenable"]["timeout"],
            retry_attempts=config["api"]["tenable"]["retry_attempts"]
        )
        
        self.deduplicator = HostDeduplicator(
            threshold=config["pipeline"]["deduplication_threshold"]
        )
        
        self.chart_generator = ChartGenerator(
            charts_dir=config["visualization"]["charts_dir"]
        )
        
        self.qualys_normalizer = QualysNormalizer()
        self.crowdstrike_normalizer = CrowdStrikeNormalizer()
        self.tenable_normalizer = TenableNormalizer()
        
        # Initialize MongoDB storage
        mongodb_config = config.get("mongodb", {})
        self.mongodb_storage = MongoDBStorage(
            connection_string=mongodb_config.get("connection_string", "mongodb://localhost:27017/"),
            database_name=mongodb_config.get("database_name", "armis_pipeline")
        )
    
    def run(self) -> Dict[str, Any]:
        """Run the complete data pipeline"""
        self.logger.info("Starting data pipeline execution")
        
        try:
            # Step 1: Fetch data from APIs
            self.logger.info("Step 1: Fetching data from APIs")
            
            # Use constrained batch sizes for mock APIs (max 2)
            batch_size = min(self.config["pipeline"]["batch_size"], 2)
            self.logger.info(f"Using batch size: {batch_size} (constrained for mock APIs)")
            
            try:
                qualys_hosts = self.qualys_client.get_all_hosts(
                    batch_size=batch_size,
                    resume_from_last=True
                )
                self.logger.info(f"Fetched {len(qualys_hosts)} Qualys hosts")
            except (APIValidationError, APIParameterError) as e:
                self.logger.error(f"Qualys API error: {e}")
                qualys_hosts = []
            
            try:
                crowdstrike_hosts = self.crowdstrike_client.get_all_hosts(
                    batch_size=batch_size,
                    resume_from_last=True
                )
                self.logger.info(f"Fetched {len(crowdstrike_hosts)} CrowdStrike hosts")
            except (APIValidationError, APIParameterError) as e:
                self.logger.error(f"CrowdStrike API error: {e}")
                crowdstrike_hosts = []

            try:
                tenable_hosts = self.tenable_client.get_all_hosts(
                    resume_from_last=True
                )
                self.logger.info(f"Fetched {len(tenable_hosts)} Tenable hosts")
            except (APIValidationError, APIParameterError) as e:
                self.logger.error(f"Tenable API error: {e}")
                tenable_hosts = []
            
            # Step 1.5: Store raw data in MongoDB
            self.logger.info("Step 1.5: Storing raw data in MongoDB")
            stored_qualys = self.mongodb_storage.store_raw_hosts("qualys", qualys_hosts)
            stored_crowdstrike = self.mongodb_storage.store_raw_hosts("crowdstrike", crowdstrike_hosts)
            stored_tenable = self.mongodb_storage.store_raw_hosts("tenable", tenable_hosts)
            self.logger.info(f"Stored {stored_qualys} Qualys, {stored_crowdstrike} CrowdStrike, and {stored_tenable} Tenable hosts")
            
            # Step 2: Normalize data
            self.logger.info("Step 2: Normalizing data")
            normalized_hosts = []
            
            for host_data in qualys_hosts:
                try:
                    normalized_host = self.qualys_normalizer.normalize(host_data)
                    normalized_hosts.append(normalized_host)
                except Exception as e:
                    self.logger.exception(f"Failed to normalize Qualys host {host_data.get('_id', 'unknown')}")
            
            for host_data in crowdstrike_hosts:
                try:
                    normalized_host = self.crowdstrike_normalizer.normalize(host_data)
                    normalized_hosts.append(normalized_host)
                except Exception as e:
                    self.logger.exception(f"Failed to normalize CrowdStrike host {host_data.get('_id', 'unknown')}")

            for host_data in tenable_hosts:
                try:
                    normalized_host = self.tenable_normalizer.normalize(host_data)
                    normalized_hosts.append(normalized_host)
                except Exception as e:
                    self.logger.exception(f"Failed to normalize Tenable host {host_data.get('_id', 'unknown')}")
            
            self.logger.info(f"Normalized {len(normalized_hosts)} hosts")
            
            # Step 2.5: Store normalized data in MongoDB
            self.logger.info("Step 2.5: Storing normalized data in MongoDB")
            stored_normalized = self.mongodb_storage.store_normalized_hosts(normalized_hosts)
            self.logger.info(f"Stored {stored_normalized} normalized hosts")
            
            # Step 3: Deduplicate hosts
            self.logger.info("Step 3: Deduplicating hosts")
            deduplication_stats = self.deduplicator.get_duplication_stats(normalized_hosts)
            deduplicated_hosts = self.deduplicator.deduplicate_hosts(normalized_hosts)
            
            self.logger.info(f"Deduplication stats: {deduplication_stats}")
            
            # Step 3.5: Store deduplicated data in MongoDB
            self.logger.info("Step 3.5: Storing deduplicated data in MongoDB")
            stored_deduplicated = self.mongodb_storage.store_deduplicated_hosts(deduplicated_hosts, deduplication_stats)
            self.logger.info(f"Stored {stored_deduplicated} deduplicated hosts")
            
            # Step 4: Generate visualizations
            self.logger.info("Step 4: Generating visualizations")
            
            # Generate real-time charts
            realtime_charts = self.chart_generator.generate_all_charts(deduplicated_hosts)
            self.logger.info(f"Generated real-time charts: {list(realtime_charts.keys())}")
            
            # Generate time-series charts
            try:
                historical_data = self.mongodb_storage.get_timeseries_data(days_back=30)
                if historical_data:
                    timeseries_charts = self.chart_generator.generate_timeseries_charts(historical_data)
                    self.logger.info(f"Generated time-series charts: {list(timeseries_charts.keys())}")
                else:
                    timeseries_charts = {}
                    self.logger.info("No historical data available for time-series charts")
            except Exception:
                timeseries_charts = {}
                self.logger.exception("Failed to generate time-series charts")
            
            # Combine all charts
            all_charts = {**realtime_charts, **timeseries_charts}
            
            # Step 5: Prepare results
            results = {
                "pipeline_status": "completed",
                "raw_data": {
                    "qualys_hosts": len(qualys_hosts),
                    "crowdstrike_hosts": len(crowdstrike_hosts),
                    "tenable_hosts": len(tenable_hosts)
                },
                "normalized_hosts": len(normalized_hosts),
                "deduplication_stats": deduplication_stats,
                "final_hosts": len(deduplicated_hosts),
                "charts_generated": {
                    "realtime": realtime_charts,
                    "timeseries": timeseries_charts,
                    "all": all_charts
                },
                "mongodb_storage": {
                    "raw_qualys_stored": stored_qualys,
                    "raw_crowdstrike_stored": stored_crowdstrike,
                    "raw_tenable_stored": stored_tenable,
                    "normalized_stored": stored_normalized,
                    "deduplicated_stored": stored_deduplicated
                },
                "timestamp": str(datetime.now())
            }
            
            self.logger.info("Data pipeline completed successfully")
            return results
            
        except Exception as e:
            self.logger.exception("Pipeline execution failed")
            return {
                "pipeline_status": "failed",
                "error": str(e),
                "timestamp": str(datetime.now())
            }
    
    def get_host_summary(self, hosts: List[UnifiedHost]) -> Dict[str, Any]:
        """Generate summary statistics for hosts"""
        if not hosts:
            return {}
        
        # OS distribution
        os_counts: Dict[str, int] = {}
        vendor_counts: Dict[str, int] = {}
        cloud_counts: Dict[str, int] = {}
        
        for host in hosts:
            # OS counts
            os_name = host.os_name or "Unknown"
            os_counts[os_name] = os_counts.get(os_name, 0) + 1
            
            # Vendor counts
            vendor = host.vendor or "Unknown"
            vendor_counts[vendor] = vendor_counts.get(vendor, 0) + 1
            
            # Cloud provider counts
            provider = host.cloud_provider or "On-Premise"
            cloud_counts[provider] = cloud_counts.get(provider, 0) + 1
        
        return {
            "total_hosts": len(hosts),
            "os_distribution": os_counts,
            "vendor_distribution": vendor_counts,
            "cloud_provider_distribution": cloud_counts
        }
    
    def get_stored_hosts(self, limit: Optional[int] = None) -> List[UnifiedHost]:
        """Retrieve deduplicated hosts from MongoDB storage"""
        return self.mongodb_storage.get_deduplicated_hosts(limit)
    
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """Get pipeline statistics from MongoDB storage"""
        return self.mongodb_storage.get_pipeline_stats()
    
    def generate_timeseries_visualizations(self, days_back: int = 30) -> Dict[str, str]:
        """
        Generate time-series visualizations from historical data
        
        Args:
            days_back: Number of days to look back for historical data
            
        Returns:
            Dictionary with generated chart file paths
        """
        self.logger.info(f"Generating time-series visualizations for last {days_back} days")
        
        try:
            historical_data = self.mongodb_storage.get_timeseries_data(days_back=days_back)
            if historical_data:
                charts = self.chart_generator.generate_timeseries_charts(historical_data)
                self.logger.info(f"Generated time-series charts: {list(charts.keys())}")
                return charts
            else:
                self.logger.warning("No historical data available for time-series charts")
                return {}
        except Exception as e:
            self.logger.error(f"Failed to generate time-series visualizations: {e}")
            return {}
    
    def close(self):
        """Close MongoDB connection and API clients"""
        self.mongodb_storage.close()
        self.qualys_client.close()
        self.crowdstrike_client.close() 
        self.tenable_client.close()