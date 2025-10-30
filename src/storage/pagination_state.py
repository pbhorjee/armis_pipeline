"""
MongoDB-based pagination state manager for API clients

This module manages the last used skip parameters for API pagination,
ensuring multiple instances can coordinate and resume from the correct position.
"""

import logging
from datetime import datetime
from typing import Dict, Any, Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.collection import Collection
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError


class PaginationStateManager:
    """Manages pagination state for API clients using MongoDB"""
    
    def __init__(self, connection_string: str = "mongodb://localhost:27017/", 
                 database_name: str = "armis_pipeline"):
        self.connection_string = connection_string
        self.database_name = database_name
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None
        self.collection: Optional[Collection] = None
        self.logger = logging.getLogger(__name__)
        
        # Collection name for pagination state
        self.pagination_collection = "api_pagination_state"
        
        self._connect()
    
    def _connect(self) -> None:
        """Establish connection to MongoDB"""
        try:
            self.client = MongoClient(self.connection_string, serverSelectionTimeoutMS=5000)
            if self.client is None:
                raise ConnectionFailure("Failed to create MongoDB client")
            
            self.client.admin.command('ping')
            self.db = self.client[self.database_name]
            self.collection = self.db[self.pagination_collection]
            
            # Create indexes for efficient queries
            self.collection.create_index([("api_name", 1)], unique=True)
            self.collection.create_index([("last_updated", -1)])
            
            self.logger.info(f"Connected to MongoDB for pagination state management")
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            self.logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def get_last_skip(self, api_name: str) -> int:
        """
        Get the last used skip parameter for an API
        
        Args:
            api_name: Name of the API (e.g., 'qualys', 'crowdstrike', 'tenable')
            
        Returns:
            Last used skip parameter, defaults to 0 if not found
        """
        if self.collection is None:
            self.logger.warning("MongoDB not connected, returning skip=0")
            return 0
        
        try:
            doc = self.collection.find_one({"api_name": api_name})
            if doc:
                last_skip = doc.get("last_skip", 0)
                self.logger.info(f"Retrieved last skip for {api_name}: {last_skip}")
                return last_skip
            else:
                self.logger.info(f"No previous state found for {api_name}, starting from skip=0")
                return 0
        except Exception as e:
            self.logger.error(f"Error retrieving skip for {api_name}: {e}")
            return 0
    
    def update_skip(self, api_name: str, skip: int, total_fetched: int = 0, 
                   batch_size: int = 0) -> None:
        """
        Update the last used skip parameter for an API
        
        Args:
            api_name: Name of the API
            skip: Current skip parameter
            total_fetched: Total number of records fetched so far
            batch_size: Size of the last batch fetched
        """
        if self.collection is None:
            self.logger.warning("MongoDB not connected, cannot update skip")
            return
        
        try:
            update_doc = {
                "api_name": api_name,
                "last_skip": skip,
                "total_fetched": total_fetched,
                "batch_size": batch_size,
                "last_updated": datetime.utcnow(),
                "status": "active"
            }
            
            self.collection.update_one(
                {"api_name": api_name},
                {"$set": update_doc},
                upsert=True
            )
            
            self.logger.info(f"Updated skip for {api_name}: {skip} (total_fetched: {total_fetched})")
        except Exception as e:
            self.logger.error(f"Error updating skip for {api_name}: {e}")
    
    def reset_skip(self, api_name: str) -> None:
        """
        Reset the skip parameter for an API to 0
        
        Args:
            api_name: Name of the API to reset
        """
        if self.collection is None:
            self.logger.warning("MongoDB not connected, cannot reset skip")
            return
        
        try:
            self.collection.update_one(
                {"api_name": api_name},
                {
                    "$set": {
                        "last_skip": 0,
                        "total_fetched": 0,
                        "batch_size": 0,
                        "last_updated": datetime.utcnow(),
                        "status": "reset"
                    }
                },
                upsert=True
            )
            
            self.logger.info(f"Reset skip for {api_name} to 0")
        except Exception as e:
            self.logger.error(f"Error resetting skip for {api_name}: {e}")
    
    def get_pagination_stats(self) -> Dict[str, Any]:
        """
        Get pagination statistics for all APIs
        
        Returns:
            Dictionary with pagination statistics
        """
        if self.collection is None:
            return {"error": "MongoDB not connected"}
        
        try:
            stats = {
                "total_apis": self.collection.count_documents({}),
                "apis": []
            }
            
            for doc in self.collection.find():
                api_stats = {
                    "api_name": doc.get("api_name"),
                    "last_skip": doc.get("last_skip", 0),
                    "total_fetched": doc.get("total_fetched", 0),
                    "batch_size": doc.get("batch_size", 0),
                    "last_updated": doc.get("last_updated"),
                    "status": doc.get("status", "unknown")
                }
                stats["apis"].append(api_stats)
            
            return stats
        except Exception as e:
            self.logger.error(f"Error getting pagination stats: {e}")
            return {"error": str(e)}
    
    def cleanup_old_states(self, days_old: int = 30) -> int:
        """
        Clean up old pagination states
        
        Args:
            days_old: Remove states older than this many days
            
        Returns:
            Number of documents removed
        """
        if self.collection is None:
            return 0
        
        try:
            from datetime import timedelta
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            result = self.collection.delete_many({
                "last_updated": {"$lt": cutoff_date}
            })
            
            removed_count = result.deleted_count
            self.logger.info(f"Cleaned up {removed_count} old pagination states")
            return removed_count
        except Exception as e:
            self.logger.error(f"Error cleaning up old states: {e}")
            return 0
    
    def close(self) -> None:
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            self.logger.info("MongoDB pagination state connection closed")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close() 

class TenablePaginationStateManager:
    """Manages cursor-based pagination state for Tenable API"""
    
    def __init__(self, connection_string: str = "mongodb://localhost:27017/", 
                 database_name: str = "armis_pipeline"):
        self.connection_string = connection_string
        self.database_name = database_name
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None
        self.collection: Optional[Collection] = None
        self.logger = logging.getLogger(__name__)
        
        # Collection name for Tenable cursor pagination state
        self.pagination_collection = "tenable_pagination_state"
        
        self._connect()
    
    def _connect(self) -> None:
        """Establish connection to MongoDB"""
        try:
            self.client = MongoClient(self.connection_string, serverSelectionTimeoutMS=5000)
            if self.client is None:
                raise ConnectionFailure("Failed to create MongoDB client")
            
            self.client.admin.command('ping')
            self.db = self.client[self.database_name]
            self.collection = self.db[self.pagination_collection]
            
            # Create indexes for efficient queries
            self.collection.create_index([("api_name", 1)], unique=True)
            self.collection.create_index([("last_updated", -1)])
            
            self.logger.info(f"Connected to MongoDB for Tenable pagination state management")
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            self.logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def get_last_cursor(self, api_name: str) -> Optional[str]:
        """
        Get the last used cursor for an API
        
        Args:
            api_name: Name of the API (e.g., 'tenable')
            
        Returns:
            Last used cursor, None if not found or starting fresh
        """
        if self.collection is None:
            self.logger.warning("MongoDB not connected, returning cursor=None")
            return None
        
        try:
            doc = self.collection.find_one({"api_name": api_name})
            if doc:
                last_cursor = doc.get("last_cursor")
                self.logger.info(f"Retrieved last cursor for {api_name}: {last_cursor}")
                return last_cursor
            else:
                self.logger.info(f"No previous state found for {api_name}, starting fresh")
                return None
        except Exception as e:
            self.logger.error(f"Error retrieving cursor for {api_name}: {e}")
            return None
    
    def update_cursor(self, api_name: str, cursor: Optional[str], total_fetched: int = 0, 
                     batch_size: int = 0, is_complete: bool = False) -> None:
        """
        Update the last used cursor for an API
        
        Args:
            api_name: Name of the API
            cursor: Current cursor (None means no more data)
            total_fetched: Total number of records fetched so far
            batch_size: Size of the last batch fetched
            is_complete: Whether pagination is complete
        """
        if self.collection is None:
            self.logger.warning("MongoDB not connected, cannot update cursor")
            return
        
        try:
            update_doc = {
                "api_name": api_name,
                "last_cursor": cursor,
                "total_fetched": total_fetched,
                "batch_size": batch_size,
                "last_updated": datetime.utcnow(),
                "status": "complete" if is_complete else "active"
            }
            
            self.collection.update_one(
                {"api_name": api_name},
                {"$set": update_doc},
                upsert=True
            )
            
            status_msg = "complete" if is_complete else f"cursor: {cursor}"
            self.logger.info(f"Updated cursor for {api_name}: {status_msg} (total_fetched: {total_fetched})")
        except Exception as e:
            self.logger.error(f"Error updating cursor for {api_name}: {e}")
    
    def reset_cursor(self, api_name: str) -> None:
        """
        Reset the cursor for an API to start fresh
        
        Args:
            api_name: Name of the API to reset
        """
        if self.collection is None:
            self.logger.warning("MongoDB not connected, cannot reset cursor")
            return
        
        try:
            self.collection.update_one(
                {"api_name": api_name},
                {
                    "$set": {
                        "last_cursor": None,
                        "total_fetched": 0,
                        "batch_size": 0,
                        "last_updated": datetime.utcnow(),
                        "status": "reset"
                    }
                },
                upsert=True
            )
            
            self.logger.info(f"Reset cursor for {api_name}")
        except Exception as e:
            self.logger.error(f"Error resetting cursor for {api_name}: {e}")
    
    def get_pagination_stats(self) -> Dict[str, Any]:
        """
        Get pagination statistics for all APIs
        
        Returns:
            Dictionary with pagination statistics
        """
        if self.collection is None:
            return {"error": "MongoDB not connected"}
        
        try:
            stats = {
                "total_apis": self.collection.count_documents({}),
                "apis": []
            }
            
            for doc in self.collection.find():
                api_stats = {
                    "api_name": doc.get("api_name"),
                    "last_cursor": doc.get("last_cursor"),
                    "total_fetched": doc.get("total_fetched", 0),
                    "batch_size": doc.get("batch_size", 0),
                    "last_updated": doc.get("last_updated"),
                    "status": doc.get("status", "unknown")
                }
                stats["apis"].append(api_stats)
            
            return stats
        except Exception as e:
            self.logger.error(f"Error getting pagination stats: {e}")
            return {"error": str(e)}
    
    def close(self) -> None:
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            self.logger.info("MongoDB Tenable pagination state connection closed")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close() 