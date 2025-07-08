#!/usr/bin/env python3
"""
MongoDB Setup Script for Armis Data Pipeline

This script sets up the MongoDB database, collections, indexes, and initial configuration
for the Armis data pipeline.
"""

import sys
import os
from datetime import datetime
from typing import Dict, Any

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from pymongo import MongoClient, ASCENDING, DESCENDING, TEXT
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError


class MongoDBSetup:
    """MongoDB setup and configuration manager"""
    
    def __init__(self, connection_string: str = "mongodb://localhost:27017/", 
                 database_name: str = "armis_pipeline"):
        self.connection_string = connection_string
        self.database_name = database_name
        self.client = None
        self.db = None
        
    def connect(self) -> bool:
        """Establish connection to MongoDB"""
        try:
            print(f"🔌 Connecting to MongoDB at {self.connection_string}...")
            self.client = MongoClient(self.connection_string, serverSelectionTimeoutMS=5000)
            # Test the connection
            if self.client is None:
                raise ConnectionFailure("Failed to create MongoDB client")
            self.client.admin.command('ping')
            self.db = self.client[self.database_name]
            print(f"✅ Successfully connected to MongoDB")
            print(f"📊 Database: {self.database_name}")
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            print(f"❌ Failed to connect to MongoDB: {e}")
            return False
    
    def create_collections(self):
        """Create all required collections"""
        print("\n📁 Creating collections...")
        
        collections = [
            "raw_hosts",
            "normalized_hosts", 
            "deduplicated_hosts",
            "pipeline_runs",
            "host_metadata",
            "vendor_configs",
            "api_pagination_state"
        ]
        
        for collection_name in collections:
            if collection_name not in self.db.list_collection_names():
                self.db.create_collection(collection_name)
                print(f"   ✅ Created collection: {collection_name}")
            else:
                print(f"   ℹ️  Collection already exists: {collection_name}")
    
    def create_indexes(self):
        """Create indexes for optimal query performance"""
        print("\n🔍 Creating indexes...")
        
        # Raw hosts indexes
        print("   📋 Raw hosts indexes...")
        raw_hosts = self.db.raw_hosts
        raw_hosts.create_index([("vendor", ASCENDING)])
        raw_hosts.create_index([("ingested_at", DESCENDING)])
        raw_hosts.create_index([("pipeline_run_id", ASCENDING)])
        print("      ✅ Created indexes for raw_hosts")
        
        # Normalized hosts indexes
        print("   📋 Normalized hosts indexes...")
        normalized_hosts = self.db.normalized_hosts
        normalized_hosts.create_index([("hostname", ASCENDING)])
        normalized_hosts.create_index([("ip_address", ASCENDING)])
        normalized_hosts.create_index([("vendor", ASCENDING)])
        normalized_hosts.create_index([("os_name", ASCENDING)])
        normalized_hosts.create_index([("last_seen", DESCENDING)])
        normalized_hosts.create_index([("normalized_at", DESCENDING)])
        normalized_hosts.create_index([("pipeline_run_id", ASCENDING)])
        # Text index for search
        normalized_hosts.create_index([("hostname", TEXT), ("ip_address", TEXT)])
        print("      ✅ Created indexes for normalized_hosts")
        
        # Deduplicated hosts indexes
        print("   📋 Deduplicated hosts indexes...")
        deduplicated_hosts = self.db.deduplicated_hosts
        deduplicated_hosts.create_index([("hostname", ASCENDING)], unique=True)
        deduplicated_hosts.create_index([("ip_address", ASCENDING)])
        deduplicated_hosts.create_index([("vendor", ASCENDING)])
        deduplicated_hosts.create_index([("os_name", ASCENDING)])
        deduplicated_hosts.create_index([("last_seen", DESCENDING)])
        deduplicated_hosts.create_index([("first_seen", ASCENDING)])
        deduplicated_hosts.create_index([("cloud_provider", ASCENDING)])
        deduplicated_hosts.create_index([("deduplicated_at", DESCENDING)])
        deduplicated_hosts.create_index([("pipeline_run_id", ASCENDING)])
        # Text index for search
        deduplicated_hosts.create_index([("hostname", TEXT), ("ip_address", TEXT), ("os_name", TEXT)])
        print("      ✅ Created indexes for deduplicated_hosts")
        
        # Pipeline runs indexes
        print("   📋 Pipeline runs indexes...")
        pipeline_runs = self.db.pipeline_runs
        pipeline_runs.create_index([("deduplicated_at", DESCENDING)])
        pipeline_runs.create_index([("pipeline_run_id", ASCENDING)])
        print("      ✅ Created indexes for pipeline_runs")
        
        # Host metadata indexes
        print("   📋 Host metadata indexes...")
        host_metadata = self.db.host_metadata
        host_metadata.create_index([("host_id", ASCENDING)], unique=True)
        host_metadata.create_index([("metadata_type", ASCENDING)])
        host_metadata.create_index([("updated_at", DESCENDING)])
        print("      ✅ Created indexes for host_metadata")
        
        # Vendor configs indexes
        print("   📋 Vendor configs indexes...")
        vendor_configs = self.db.vendor_configs
        vendor_configs.create_index([("vendor_name", ASCENDING)], unique=True)
        vendor_configs.create_index([("is_active", ASCENDING)])
        print("      ✅ Created indexes for vendor_configs")
        
        # API pagination state indexes
        print("   📋 API pagination state indexes...")
        api_pagination_state = self.db.api_pagination_state
        api_pagination_state.create_index([("api_name", ASCENDING)], unique=True)
        api_pagination_state.create_index([("last_updated", DESCENDING)])
        print("      ✅ Created indexes for api_pagination_state")
    
    def create_initial_data(self):
        """Create initial configuration data"""
        print("\n📝 Creating initial data...")
        
        # Create vendor configurations
        vendor_configs = [
            {
                "vendor_name": "qualys",
                "display_name": "Qualys",
                "is_active": True,
                "api_endpoint": "https://api.recruiting.app.silk.security/api/qualys",
                "data_schema": "qualys_host_schema",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            },
            {
                "vendor_name": "crowdstrike",
                "display_name": "CrowdStrike",
                "is_active": True,
                "api_endpoint": "https://api.recruiting.app.silk.security/api/crowdstrike",
                "data_schema": "crowdstrike_host_schema",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
        ]
        
        for config in vendor_configs:
            self.db.vendor_configs.update_one(
                {"vendor_name": config["vendor_name"]},
                {"$set": config},
                upsert=True
            )
        print("   ✅ Created vendor configurations")
        
        # Create database metadata
        db_metadata = {
            "database_name": self.database_name,
            "version": "1.0.0",
            "created_at": datetime.utcnow(),
            "last_updated": datetime.utcnow(),
            "collections": {
                "raw_hosts": "Original vendor data with metadata",
                "normalized_hosts": "Unified host schema after normalization",
                "deduplicated_hosts": "Final deduplicated hosts",
                "pipeline_runs": "Pipeline execution metadata",
                "host_metadata": "Additional host metadata and annotations",
                "vendor_configs": "Vendor-specific configurations",
                "api_pagination_state": "API pagination state for resume functionality"
            },
            "indexes": {
                "raw_hosts": ["vendor", "ingested_at", "pipeline_run_id"],
                "normalized_hosts": ["hostname", "ip_address", "vendor", "os_name", "last_seen", "text_search"],
                "deduplicated_hosts": ["hostname(unique)", "ip_address", "vendor", "os_name", "last_seen", "text_search"],
                "pipeline_runs": ["deduplicated_at", "pipeline_run_id"],
                "host_metadata": ["host_id(unique)", "metadata_type", "updated_at"],
                "vendor_configs": ["vendor_name(unique)", "is_active"],
                "api_pagination_state": ["api_name(unique)", "last_updated"]
            }
        }
        
        self.db.host_metadata.update_one(
            {"metadata_type": "database_info"},
            {"$set": db_metadata},
            upsert=True
        )
        print("   ✅ Created database metadata")
    
    def create_views(self):
        """Create MongoDB views for common queries"""
        print("\n👁️  Creating database views...")
        
        try:
            # View for recent hosts (last 30 days)
            pipeline_recent = [
                {
                    "$match": {
                        "last_seen": {
                            "$gte": datetime.utcnow().replace(day=datetime.utcnow().day - 30)
                        }
                    }
                },
                {
                    "$project": {
                        "hostname": 1,
                        "ip_address": 1,
                        "os_name": 1,
                        "vendor": 1,
                        "last_seen": 1,
                        "days_since_seen": {
                            "$floor": {
                                "$divide": [
                                    {"$subtract": [datetime.utcnow(), "$last_seen"]},
                                    1000 * 60 * 60 * 24
                                ]
                            }
                        }
                    }
                }
            ]
            
            self.db.create_collection("recent_hosts", viewOn="deduplicated_hosts", pipeline=pipeline_recent)
            print("   ✅ Created view: recent_hosts")
            
            # View for host statistics
            pipeline_stats = [
                {
                    "$group": {
                        "_id": None,
                        "total_hosts": {"$sum": 1},
                        "os_distribution": {"$push": "$os_name"},
                        "vendor_distribution": {"$push": "$vendor"},
                        "cloud_distribution": {"$push": "$cloud_provider"}
                    }
                },
                {
                    "$project": {
                        "_id": 0,
                        "total_hosts": 1,
                        "os_distribution": 1,
                        "vendor_distribution": 1,
                        "cloud_distribution": 1
                    }
                }
            ]
            
            self.db.create_collection("host_statistics", viewOn="deduplicated_hosts", pipeline=pipeline_stats)
            print("   ✅ Created view: host_statistics")
            
        except Exception as e:
            print(f"   ⚠️  Could not create views (MongoDB 4.2+ required): {e}")
    
    def validate_setup(self):
        """Validate the database setup"""
        print("\n🔍 Validating setup...")
        
        # Check collections
        expected_collections = [
            "raw_hosts", "normalized_hosts", "deduplicated_hosts", 
            "pipeline_runs", "host_metadata", "vendor_configs", "api_pagination_state"
        ]
        
        existing_collections = self.db.list_collection_names()
        missing_collections = [col for col in expected_collections if col not in existing_collections]
        
        if missing_collections:
            print(f"   ❌ Missing collections: {missing_collections}")
            return False
        else:
            print("   ✅ All collections exist")
        
        # Check indexes
        collections_with_indexes = {
            "raw_hosts": ["vendor_1", "ingested_at_-1", "pipeline_run_id_1"],
            "normalized_hosts": ["hostname_1", "ip_address_1", "vendor_1", "os_name_1"],
            "deduplicated_hosts": ["hostname_1", "ip_address_1", "vendor_1", "os_name_1"]
        }
        
        for collection_name, expected_indexes in collections_with_indexes.items():
            collection = self.db[collection_name]
            indexes = [idx["name"] for idx in collection.list_indexes()]
            
            missing_indexes = [idx for idx in expected_indexes if idx not in indexes]
            if missing_indexes:
                print(f"   ❌ Missing indexes in {collection_name}: {missing_indexes}")
            else:
                print(f"   ✅ {collection_name} indexes verified")
        
        # Check initial data
        vendor_count = self.db.vendor_configs.count_documents({})
        if vendor_count >= 2:
            print("   ✅ Vendor configurations verified")
        else:
            print(f"   ❌ Expected 2+ vendor configs, found {vendor_count}")
        
        return True
    
    def show_database_info(self):
        """Display database information"""
        print("\n📊 Database Information:")
        print("=" * 50)
        
        # Database stats
        db_stats = self.db.command("dbStats")
        print(f"Database: {self.database_name}")
        print(f"Collections: {db_stats['collections']}")
        print(f"Data size: {db_stats['dataSize'] / 1024:.2f} KB")
        print(f"Storage size: {db_stats['storageSize'] / 1024:.2f} KB")
        print(f"Index size: {db_stats['indexSize'] / 1024:.2f} KB")
        
        # Collection details
        print(f"\nCollections:")
        for collection_name in self.db.list_collection_names():
            collection = self.db[collection_name]
            doc_count = collection.count_documents({})
            indexes = len(list(collection.list_indexes()))
            print(f"  {collection_name}: {doc_count} documents, {indexes} indexes")
        
        # Vendor configs
        print(f"\nVendor Configurations:")
        for config in self.db.vendor_configs.find():
            print(f"  {config['vendor_name']}: {config['display_name']} ({'Active' if config['is_active'] else 'Inactive'})")
    
    def setup(self) -> bool:
        """Complete database setup"""
        print("🚀 MongoDB Setup for Armis Data Pipeline")
        print("=" * 60)
        
        # Connect to MongoDB
        if not self.connect():
            return False
        
        try:
            # Create collections
            self.create_collections()
            
            # Create indexes
            self.create_indexes()
            
            # Create initial data
            self.create_initial_data()
            
            # Create views (optional)
            self.create_views()
            
            # Validate setup
            if self.validate_setup():
                print("\n✅ MongoDB setup completed successfully!")
                
                # Show database info
                self.show_database_info()
                
                print(f"\n💡 Next steps:")
                print(f"   - Run 'python test_mongodb.py' to test connection")
                print(f"   - Run 'python demo_mongodb_integration.py' for integration demo")
                print(f"   - Run 'python test_pipeline.py' for full pipeline test")
                
                return True
            else:
                print("\n❌ MongoDB setup validation failed!")
                return False
                
        except Exception as e:
            print(f"\n❌ Setup failed: {e}")
            return False
        finally:
            if self.client:
                self.client.close()
                print("\n🔌 MongoDB connection closed")


def main():
    """Main setup function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="MongoDB Setup for Armis Data Pipeline")
    parser.add_argument("--connection-string", 
                       default="mongodb://localhost:27017/",
                       help="MongoDB connection string")
    parser.add_argument("--database-name", 
                       default="armis_pipeline",
                       help="Database name")
    parser.add_argument("--validate-only", 
                       action="store_true",
                       help="Only validate existing setup")
    
    args = parser.parse_args()
    
    setup = MongoDBSetup(
        connection_string=args.connection_string,
        database_name=args.database_name
    )
    
    if args.validate_only:
        if setup.connect():
            setup.validate_setup()
            setup.show_database_info()
            setup.client.close()
    else:
        success = setup.setup()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main() 