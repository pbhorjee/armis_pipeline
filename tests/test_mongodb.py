#!/usr/bin/env python3
"""
Simple script to test MongoDB functionality
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.storage import MongoDBStorage


def test_mongodb_connection():
    """Test MongoDB connection and basic operations"""
    print("🧪 Testing MongoDB Connection")
    print("=" * 40)
    
    try:
        storage = MongoDBStorage()
        print("✅ MongoDB connection successful!")
        
        print("\n📊 Getting pipeline statistics...")
        stats = storage.get_pipeline_stats()
        print(f"   Raw hosts: {stats.get('raw_hosts_count', 0)}")
        print(f"   Normalized hosts: {stats.get('normalized_hosts_count', 0)}")
        print(f"   Deduplicated hosts: {stats.get('deduplicated_hosts_count', 0)}")
        
        print("\n📋 Retrieving deduplicated hosts...")
        hosts = storage.get_deduplicated_hosts(limit=5)
        print(f"   Retrieved {len(hosts)} hosts")
        
        if hosts:
            print("   Sample hosts:")
            for i, host in enumerate(hosts[:3]):
                print(f"     {i+1}. {host.hostname} ({host.ip_address}) - {host.os_name}")
        
        storage.close()
        print("\n✅ MongoDB test completed successfully!")
        
    except Exception as e:
        print(f"❌ MongoDB test failed: {e}")
        print("\n💡 Make sure MongoDB is running on localhost:27017")
        print("   You can start MongoDB with: docker run -d -p 27017:27017 --name mongodb mongo:latest")


if __name__ == "__main__":
    test_mongodb_connection() 