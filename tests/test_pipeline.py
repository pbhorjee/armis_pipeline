#!/usr/bin/env python3
"""
Simple test script to verify the pipeline works with provided API examples
"""

import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.normalization import QualysNormalizer, CrowdStrikeNormalizer, TenableNormalizer
from src.deduplication import HostDeduplicator
from src.visualization import ChartGenerator
from src.storage import MongoDBStorage


def load_test_data():
    """Load test data from the API examples"""
    qualys_data = []
    crowdstrike_data = []
    tenable_data = []
    
    
    qualys_file = "sample_data/api.qualys.hosts.get.json"
    if os.path.exists(qualys_file):
        with open(qualys_file, 'r') as f:
            qualys_data = json.load(f)
    
    
    crowdstrike_file = "sample_data/api.crowdstrike.hosts.get.json"
    if os.path.exists(crowdstrike_file):
        with open(crowdstrike_file, 'r') as f:
            crowdstrike_data = json.load(f)[:5]  # Take first 5 for testing
    
    # Generate some Tenable test data since no sample file exists yet
    tenable_data = [
        {
            "id": "tenable-001",
            "hostname": "srv-tenable-01",
            "ipv4": "192.168.10.10",
            "operating_system": "Linux",
            "system_type": "Ubuntu 20.04",
            "first_seen": "2023-01-01T00:00:00Z",
            "last_seen": "2023-12-01T00:00:00Z"
        },
        {
            "id": "tenable-002",
            "hostname": "ws-tenable-02",
            "private_ip": "10.0.0.50",
            "os": "Windows",
            "os_version": "Windows 10",
            "created_at": "2023-06-01T00:00:00Z",
            "updated_at": "2023-12-01T00:00:00Z"
        }
    ]
    
    return qualys_data, crowdstrike_data, tenable_data


def test_pipeline():
    """Test the complete pipeline with sample data"""
    print("🧪 Testing Armis Data Pipeline")
    print("=" * 50)
    
    # Initialize MongoDB storage
    print("🗄️  Initializing MongoDB storage...")
    try:
        mongodb_storage = MongoDBStorage()
        print("   ✅ MongoDB connection established")
    except Exception as e:
        print(f"   ❌ MongoDB connection failed: {e}")
        print("   ⚠️  Continuing without MongoDB storage")
        mongodb_storage = None
    
    # Load test data
    print("📥 Loading test data...")
    qualys_data, crowdstrike_data, tenable_data = load_test_data()
    
    print(f"   Qualys hosts: {len(qualys_data)}")
    print(f"   CrowdStrike hosts: {len(crowdstrike_data)}")
    print(f"   Tenable hosts: {len(tenable_data)}")
    
    # Step 1: Store raw data in MongoDB
    if mongodb_storage:
        print("\n💾 Storing raw data in MongoDB...")
        stored_qualys = mongodb_storage.store_raw_hosts("qualys", qualys_data)
        stored_crowdstrike = mongodb_storage.store_raw_hosts("crowdstrike", crowdstrike_data)
        stored_tenable = mongodb_storage.store_raw_hosts("tenable", tenable_data)
        print(f"   Stored {stored_qualys} Qualys hosts, {stored_crowdstrike} CrowdStrike hosts, and {stored_tenable} Tenable hosts")
    
    # Step 2: Normalize data
    print("\n🔄 Normalizing data...")
    normalizer_qualys = QualysNormalizer()
    normalizer_crowdstrike = CrowdStrikeNormalizer()
    normalizer_tenable = TenableNormalizer()
    
    normalized_hosts = []
    
    for host_data in qualys_data:
        try:
            normalized_host = normalizer_qualys.normalize(host_data)
            normalized_hosts.append(normalized_host)
        except Exception as e:
            print(f"   Error normalizing Qualys host: {e}")
    
    for host_data in crowdstrike_data:
        try:
            normalized_host = normalizer_crowdstrike.normalize(host_data)
            normalized_hosts.append(normalized_host)
        except Exception as e:
            print(f"   Error normalizing CrowdStrike host: {e}")
    
    for host_data in tenable_data:
        try:
            normalized_host = normalizer_tenable.normalize(host_data)
            normalized_hosts.append(normalized_host)
        except Exception as e:
            print(f"   Error normalizing Tenable host: {e}")
    
    print(f"   Normalized hosts: {len(normalized_hosts)}")
    
    # Step 2.5: Store normalized data in MongoDB
    if mongodb_storage:
        print("\n💾 Storing normalized data in MongoDB...")
        stored_normalized = mongodb_storage.store_normalized_hosts(normalized_hosts)
        print(f"   Stored {stored_normalized} normalized hosts")
    
    # Step 3: Deduplicate hosts
    print("\n🔍 Deduplicating hosts...")
    deduplicator = HostDeduplicator(threshold=0.9)
    deduplication_stats = deduplicator.get_duplication_stats(normalized_hosts)
    deduplicated_hosts = deduplicator.deduplicate_hosts(normalized_hosts)
    
    print(f"   Duplication stats: {deduplication_stats}")
    print(f"   Final unique hosts: {len(deduplicated_hosts)}")
    
    # Step 3.5: Store deduplicated data in MongoDB
    if mongodb_storage:
        print("\n💾 Storing deduplicated data in MongoDB...")
        stored_deduplicated = mongodb_storage.store_deduplicated_hosts(deduplicated_hosts, deduplication_stats)
        print(f"   Stored {stored_deduplicated} deduplicated hosts")
    
    # Step 4: Generate visualizations
    print("\n📊 Generating visualizations...")
    chart_generator = ChartGenerator(charts_dir="./charts")
    chart_files = chart_generator.generate_all_charts(deduplicated_hosts)
    
    print(f"   Charts generated: {list(chart_files.keys())}")
    
    # Step 4: Display summary
    print("\n📋 Pipeline Summary")
    print("=" * 50)
    print(f"Raw Qualys hosts: {len(qualys_data)}")
    print(f"Raw CrowdStrike hosts: {len(crowdstrike_data)}")
    print(f"Raw Tenable hosts: {len(tenable_data)}")
    print(f"Normalized hosts: {len(normalized_hosts)}")
    print(f"Final unique hosts: {len(deduplicated_hosts)}")
    print(f"Deduplication rate: {deduplication_stats['duplication_rate']}%")
    
    # Show MongoDB statistics if available
    if mongodb_storage:
        print("\n🗄️  MongoDB Statistics:")
        try:
            stats = mongodb_storage.get_pipeline_stats()
            print(f"   Raw hosts: {stats.get('raw_hosts_count', 0)}")
            print(f"   Normalized hosts: {stats.get('normalized_hosts_count', 0)}")
            print(f"   Deduplicated hosts: {stats.get('deduplicated_hosts_count', 0)}")
            if 'latest_run_at' in stats:
                print(f"   Last run: {stats['latest_run_at']}")
        except Exception as e:
            print(f"   Error getting stats: {e}")
    
    # Show pagination state if available
    try:
        from src.storage.pagination_state import PaginationStateManager
        pagination_manager = PaginationStateManager()
        pagination_stats = pagination_manager.get_pagination_stats()
        
        print("\n📊 API Pagination State:")
        for api in pagination_stats.get("apis", []):
            print(f"   {api['api_name']}: skip={api['last_skip']}, total_fetched={api['total_fetched']}, status={api['status']}")
        
        pagination_manager.close()
    except Exception as e:
        print(f"\n📊 Pagination state not available: {e}")
    
    # Show some sample hosts
    print("\n📝 Sample normalized hosts:")
    for i, host in enumerate(deduplicated_hosts[:3]):
        print(f"   {i+1}. {host.hostname} ({host.ip_address}) - {host.os_name} - {host.vendor}")
    
    print(f"\n✅ Pipeline test completed successfully!")
    print(f"📁 Charts saved to: ./charts/")
    print(f"🌐 Open dashboard.html in your browser to view visualizations")
    
    # Close MongoDB connection
    if mongodb_storage:
        mongodb_storage.close()
        print("🗄️  MongoDB connection closed")


if __name__ == "__main__":
    test_pipeline() 