#!/usr/bin/env python3
"""
Simple MongoDB Setup Script for Armis Data Pipeline

Quick setup script for MongoDB collections and basic configuration.
"""

import sys
import os
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


def setup_mongodb_simple() -> None:
    """Simple MongoDB setup"""
    print("🚀 Simple MongoDB Setup for Armis Data Pipeline")
    print("=" * 50)
    
    try:
        from pymongo import MongoClient, ASCENDING, DESCENDING
        from pymongo.errors import ConnectionFailure
        
        # Connect to MongoDB
        print("🔌 Connecting to MongoDB...")
        client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        db = client["armis_pipeline"]
        print("✅ Connected to MongoDB")
        
        # Create collections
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
            if collection_name not in db.list_collection_names():
                db.create_collection(collection_name)
                print(f"   ✅ Created: {collection_name}")
            else:
                print(f"   ℹ️  Exists: {collection_name}")
        
        # Create basic indexes
        print("\n🔍 Creating indexes...")
        
        # Raw hosts
        db.raw_hosts.create_index([("vendor", ASCENDING)])
        db.raw_hosts.create_index([("ingested_at", DESCENDING)])
        print("   ✅ Raw hosts indexes")
        
        # Normalized hosts
        db.normalized_hosts.create_index([("hostname", ASCENDING)])
        db.normalized_hosts.create_index([("ip_address", ASCENDING)])
        db.normalized_hosts.create_index([("vendor", ASCENDING)])
        print("   ✅ Normalized hosts indexes")
        
        # Deduplicated hosts
        db.deduplicated_hosts.create_index([("hostname", ASCENDING)], unique=True)
        db.deduplicated_hosts.create_index([("ip_address", ASCENDING)])
        db.deduplicated_hosts.create_index([("vendor", ASCENDING)])
        print("   ✅ Deduplicated hosts indexes")
        
        # Pipeline runs
        db.pipeline_runs.create_index([("deduplicated_at", DESCENDING)])
        print("   ✅ Pipeline runs indexes")
        
        # API pagination state
        db.api_pagination_state.create_index([("api_name", ASCENDING)], unique=True)
        db.api_pagination_state.create_index([("last_updated", DESCENDING)])
        print("   ✅ API pagination state indexes")
        
        # Create vendor configs
        print("\n📝 Creating vendor configurations...")
        vendor_configs = [
            {
                "vendor_name": "qualys",
                "display_name": "Qualys",
                "is_active": True,
                "created_at": datetime.utcnow()
            },
            {
                "vendor_name": "crowdstrike", 
                "display_name": "CrowdStrike",
                "is_active": True,
                "created_at": datetime.utcnow()
            },
            {
                "vendor_name": "Tenable", 
                "display_name": "Tenable",
                "is_active": True,
                "created_at": datetime.utcnow()
            }
        ]
        
        for config in vendor_configs:
            db.vendor_configs.update_one(
                {"vendor_name": config["vendor_name"]},
                {"$set": config},
                upsert=True
            )
        print("   ✅ Vendor configurations created")
        
        # Show database info
        print("\n📊 Database Information:")
        print(f"Database: armis_pipeline")
        print(f"Collections: {len(db.list_collection_names())}")
        
        for collection_name in db.list_collection_names():
            doc_count = db[collection_name].count_documents({})
            print(f"  {collection_name}: {doc_count} documents")
        
        client.close()
        print("\n✅ MongoDB setup completed successfully!")
        print("\n💡 Next steps:")
        print("   - Run 'python test_mongodb.py' to test connection")
        print("   - Run 'python test_pipeline.py' for full pipeline test")
        
    except ImportError:
        print("❌ PyMongo not installed. Install with: pip install pymongo")
    except ConnectionFailure:
        print("❌ Could not connect to MongoDB.")
        print("💡 Make sure MongoDB is running:")
        print("   docker run -d -p 27017:27017 --name mongodb mongo:latest")
    except Exception as e:
        print(f"❌ Setup failed: {e}")


if __name__ == "__main__":
    setup_mongodb_simple() 