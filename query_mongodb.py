#!/usr/bin/env python3
"""
Script to query and display data from MongoDB
"""

import sys
import os
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.storage import MongoDBStorage


def query_mongodb_data():
    """Query and display data from MongoDB"""
    print("🔍 Querying MongoDB Data")
    print("=" * 50)
    
    try:
        storage = MongoDBStorage()
        
        # Get pipeline statistics
        print("📊 Pipeline Statistics:")
        stats = storage.get_pipeline_stats()
        print(f"   Raw hosts: {stats.get('raw_hosts_count', 0)}")
        print(f"   Normalized hosts: {stats.get('normalized_hosts_count', 0)}")
        print(f"   Deduplicated hosts: {stats.get('deduplicated_hosts_count', 0)}")
        
        if 'latest_run_at' in stats:
            print(f"   Last pipeline run: {stats['latest_run_at']}")
        
        # Get deduplicated hosts
        print(f"\n📋 Deduplicated Hosts (showing first 10):")
        hosts = storage.get_deduplicated_hosts(limit=10)
        
        if not hosts:
            print("   No deduplicated hosts found in database.")
            print("   Run the pipeline first: python test_pipeline.py")
            return
        
        print(f"   Found {len(hosts)} hosts:")
        for i, host in enumerate(hosts, 1):
            print(f"   {i:2d}. {host.hostname:<20} | {host.ip_address:<15} | {host.os_name:<15} | {host.vendor}")
        
        # Show summary statistics
        print(f"\n📈 Host Summary:")
        os_counts = {}
        vendor_counts = {}
        cloud_counts = {}
        
        for host in hosts:
            os_name = host.os_name or "Unknown"
            os_counts[os_name] = os_counts.get(os_name, 0) + 1
            
            vendor = host.vendor or "Unknown"
            vendor_counts[vendor] = vendor_counts.get(vendor, 0) + 1
            
            provider = host.cloud_provider or "On-Premise"
            cloud_counts[provider] = cloud_counts.get(provider, 0) + 1
        
        print(f"   Operating Systems:")
        for os_name, count in sorted(os_counts.items()):
            print(f"     {os_name}: {count}")
        
        print(f"   Vendors:")
        for vendor, count in sorted(vendor_counts.items()):
            print(f"     {vendor}: {count}")
        
        print(f"   Cloud Providers:")
        for provider, count in sorted(cloud_counts.items()):
            print(f"     {provider}: {count}")
        
        # Show recent hosts
        print(f"\n🕒 Recent Hosts (last 30 days):")
        recent_hosts = [h for h in hosts if (datetime.now() - h.last_seen).days <= 30]
        print(f"   {len(recent_hosts)} hosts seen in last 30 days")
        
        # Show old hosts
        old_hosts = [h for h in hosts if (datetime.now() - h.last_seen).days > 30]
        print(f"   {len(old_hosts)} hosts not seen in last 30 days")
        
        storage.close()
        print(f"\n✅ MongoDB query completed successfully!")
        
    except Exception as e:
        print(f"❌ Error querying MongoDB: {e}")
        print("\n💡 Make sure MongoDB is running and contains data from the pipeline")


if __name__ == "__main__":
    query_mongodb_data() 