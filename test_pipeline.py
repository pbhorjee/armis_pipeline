#!/usr/bin/env python3
"""
Simple test script to verify the pipeline works with provided API examples
"""

import json
import os
import sys
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.normalization import QualysNormalizer, CrowdStrikeNormalizer
from src.deduplication import HostDeduplicator
from src.visualization import ChartGenerator


def load_test_data():
    """Load test data from the API examples"""
    qualys_data = []
    crowdstrike_data = []
    
    # Load Qualys data
    qualys_file = "API request -  response examples/api.qualys.hosts.get.json"
    if os.path.exists(qualys_file):
        with open(qualys_file, 'r') as f:
            qualys_data = json.load(f)
    
    # Load CrowdStrike data (first few entries for testing)
    crowdstrike_file = "API request -  response examples/api.api.crowdstrike.hosts.get.json"
    if os.path.exists(crowdstrike_file):
        with open(crowdstrike_file, 'r') as f:
            crowdstrike_data = json.load(f)[:5]  # Take first 5 for testing
    
    return qualys_data, crowdstrike_data


def test_pipeline():
    """Test the complete pipeline with sample data"""
    print("🧪 Testing Armis Data Pipeline")
    print("=" * 50)
    
    # Load test data
    print("📥 Loading test data...")
    qualys_data, crowdstrike_data = load_test_data()
    
    print(f"   Qualys hosts: {len(qualys_data)}")
    print(f"   CrowdStrike hosts: {len(crowdstrike_data)}")
    
    # Step 1: Normalize data
    print("\n🔄 Normalizing data...")
    normalizer_qualys = QualysNormalizer()
    normalizer_crowdstrike = CrowdStrikeNormalizer()
    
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
    
    print(f"   Normalized hosts: {len(normalized_hosts)}")
    
    # Step 2: Deduplicate hosts
    print("\n🔍 Deduplicating hosts...")
    deduplicator = HostDeduplicator(threshold=0.9)
    deduplication_stats = deduplicator.get_duplication_stats(normalized_hosts)
    deduplicated_hosts = deduplicator.deduplicate_hosts(normalized_hosts)
    
    print(f"   Duplication stats: {deduplication_stats}")
    print(f"   Final unique hosts: {len(deduplicated_hosts)}")
    
    # Step 3: Generate visualizations
    print("\n📊 Generating visualizations...")
    chart_generator = ChartGenerator(charts_dir="./charts")
    chart_files = chart_generator.generate_all_charts(deduplicated_hosts)
    
    print(f"   Charts generated: {list(chart_files.keys())}")
    
    # Step 4: Display summary
    print("\n📋 Pipeline Summary")
    print("=" * 50)
    print(f"Raw Qualys hosts: {len(qualys_data)}")
    print(f"Raw CrowdStrike hosts: {len(crowdstrike_data)}")
    print(f"Normalized hosts: {len(normalized_hosts)}")
    print(f"Final unique hosts: {len(deduplicated_hosts)}")
    print(f"Deduplication rate: {deduplication_stats['duplication_rate']}%")
    
    # Show some sample hosts
    print("\n📝 Sample normalized hosts:")
    for i, host in enumerate(deduplicated_hosts[:3]):
        print(f"   {i+1}. {host.hostname} ({host.ip_address}) - {host.os_name} - {host.vendor}")
    
    print(f"\n✅ Pipeline test completed successfully!")
    print(f"📁 Charts saved to: ./charts/")
    print(f"🌐 Open dashboard.html in your browser to view visualizations")


if __name__ == "__main__":
    test_pipeline() 