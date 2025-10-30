#!/usr/bin/env python3
"""
Generate synthetic historical data for time-series visualizations (non-interactive version)
"""

import yaml
import logging
import random
from datetime import datetime, timedelta, timezone
# NOTE: use Dict[str, Any] for host data to match storage interface
from typing import List, Dict, Any

from src.storage.mongodb_storage import MongoDBStorage
from src.data_models.host import UnifiedHost

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def generate_synthetic_data(months: int = 6, cleanup: bool = True):
    """Generate synthetic historical data"""
    
    # Load configuration
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Initialize MongoDB storage
    mongodb_config = config.get("mongodb", {})
    mongodb_storage = MongoDBStorage(
        connection_string=mongodb_config.get("connection_string", "mongodb://localhost:27017/"),
        database_name=mongodb_config.get("database_name", "armis_pipeline")
    )
    
    logger = logging.getLogger(__name__)
    
    try:
        print(f"🔧 Generating {months} months of synthetic data...")
        
        # Clean up existing data if requested
        if cleanup and mongodb_storage.db is not None:
            collections = [
                mongodb_storage.raw_hosts_collection,
                mongodb_storage.normalized_hosts_collection,
                mongodb_storage.deduplicated_hosts_collection,
                mongodb_storage.pipeline_runs_collection
            ]
            
            for collection in collections:
                mongodb_storage.db[collection].delete_many({})
                logger.info(f"Cleared collection: {collection}")
        
        # Calculate start date (months ago from today)
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=months * 30)
        
        # Base host counts for growth simulation
        qualys_base = 800
        crowdstrike_base = 1200
        tenable_base = 900
        
        # Generate data for each month
        for month in range(months):
            current_date = start_date + timedelta(days=month * 30)
            
            # Calculate host counts with growth
            qualys_count = int(qualys_base * (1 + 0.02 * month + random.uniform(-0.01, 0.01)))
            crowdstrike_count = int(crowdstrike_base * (1 + 0.025 * month + random.uniform(-0.01, 0.01)))
            tenable_count = int(tenable_base * (1 + 0.022 * month + random.uniform(-0.01, 0.01)))
            
            logger.info(f"Generating data for {current_date.strftime('%Y-%m')}: {qualys_count} Qualys + {crowdstrike_count} CrowdStrike + {tenable_count} Tenable")
            
            # Generate Qualys hosts
            qualys_hosts: List[Dict[str, Any]] = []
            for i in range(qualys_count):
                host_data = {
                    "_id": f"QH-{month:02d}-{i:06d}-{random.randint(1000, 9999)}",
                    "ip_address": f"192.168.{random.randint(1, 254)}.{random.randint(1, 254)}",
                    "hostname": f"SRV-NYC-{i:03d}",
                    "os_name": random.choice(["Windows 10", "Windows 11", "Windows Server 2019", "Ubuntu 20.04"]),
                    "os_version": f"{random.randint(1, 20)}.{random.randint(0, 9)}.{random.randint(0, 9999)}",
                    "cloud_provider": random.choice(["AWS", "Azure", "GCP", "On-Premise"]),
                    "vendor": "qualys",
                    "first_seen": current_date - timedelta(days=random.randint(1, 365)),
                    "last_seen": current_date,
                    "status": random.choice(["active", "inactive", "maintenance"]),
                    "location": random.choice(["US-East", "US-West", "EU-West", "AP-Southeast"]),
                    "department": random.choice(["IT", "Engineering", "Sales", "Marketing", "Finance"]),
                    "criticality": random.choice(["low", "medium", "high", "critical"])
                }
                qualys_hosts.append(host_data)
            
            # Generate CrowdStrike hosts
            crowdstrike_hosts: List[Dict[str, Any]] = []
            for i in range(crowdstrike_count):
                host_data = {
                    "_id": f"CS-{month:02d}-{i:06d}-{random.randint(1000, 9999)}",
                    "ip_address": f"10.{random.randint(0, 255)}.{random.randint(1, 254)}.{random.randint(1, 254)}",
                    "hostname": f"WS-LAX-{i:03d}",
                    "os_name": random.choice(["Windows 10", "Windows 11", "Windows Server 2022", "Ubuntu 22.04", "RHEL 8"]),
                    "os_version": f"{random.randint(1, 20)}.{random.randint(0, 9)}.{random.randint(0, 9999)}",
                    "cloud_provider": random.choice(["Azure", "AWS", "GCP", "On-Premise"]),
                    "vendor": "crowdstrike",
                    "first_seen": current_date - timedelta(days=random.randint(1, 365)),
                    "last_seen": current_date,
                    "status": random.choice(["active", "inactive", "maintenance"]),
                    "location": random.choice(["US-East", "US-West", "EU-West", "AP-Southeast"]),
                    "department": random.choice(["IT", "Engineering", "Sales", "Marketing", "Finance"]),
                    "criticality": random.choice(["low", "medium", "high", "critical"])
                }
                crowdstrike_hosts.append(host_data)
            
            # Generate Tenable hosts
            tenable_hosts: List[Dict[str, Any]] = []
            for i in range(tenable_count):
                host_data = {
                    "_id": f"TN-{month:02d}-{i:06d}-{random.randint(1000, 9999)}",
                    "ip_address": f"172.16.{random.randint(1, 254)}.{random.randint(1, 254)}",
                    "hostname": f"SRV-SFO-{i:03d}",
                    "os_name": random.choice(["Windows 10", "Windows 11", "Windows Server 2019", "Ubuntu 20.04"]),
                    "os_version": f"{random.randint(1, 20)}.{random.randint(0, 9)}.{random.randint(0, 9999)}",
                    "cloud_provider": random.choice(["AWS", "Azure", "GCP", "On-Premise"]),
                    "vendor": "tenable",
                    "first_seen": current_date - timedelta(days=random.randint(1, 365)),
                    "last_seen": current_date,
                    "status": random.choice(["active", "inactive", "maintenance"]),
                    "location": random.choice(["US-East", "US-West", "EU-West", "AP-Southeast"]),
                    "department": random.choice(["IT", "Engineering", "Sales", "Marketing", "Finance"]),
                    "criticality": random.choice(["low", "medium", "high", "critical"])
                }
                tenable_hosts.append(host_data)
            
            # Store raw data
            stored_qualys = mongodb_storage.store_raw_hosts("qualys", qualys_hosts)
            stored_crowdstrike = mongodb_storage.store_raw_hosts("crowdstrike", crowdstrike_hosts)
            stored_tenable = mongodb_storage.store_raw_hosts("tenable", tenable_hosts)
            
            # Create normalized hosts
            normalized_hosts = []
            for host_data in qualys_hosts + crowdstrike_hosts + tenable_hosts:
                try:
                    normalized_host = UnifiedHost(
                        id=host_data["_id"],
                        ip_address=host_data["ip_address"],
                        hostname=host_data["hostname"],
                        os_name=host_data["os_name"],
                        os_version=host_data["os_version"],
                        cloud_provider=host_data["cloud_provider"],
                        vendor=host_data["vendor"],
                        first_seen=host_data["first_seen"],
                        last_seen=host_data["last_seen"],
                        mac_address=None,
                        external_ip=None,
                        instance_id=None,
                        raw_data=host_data
                    )
                    normalized_hosts.append(normalized_host)
                except Exception as e:
                    logger.warning(f"Failed to normalize host {host_data.get('_id', 'unknown')}: {e}")
            
            # Store normalized data
            stored_normalized = mongodb_storage.store_normalized_hosts(normalized_hosts)
            
            # Simulate deduplication
            unique_hosts = {}
            for host in normalized_hosts:
                if host.ip_address not in unique_hosts:
                    unique_hosts[host.ip_address] = host
                else:
                    # Merge hosts (take the one with later last_seen)
                    existing = unique_hosts[host.ip_address]
                    if host.last_seen > existing.last_seen:
                        unique_hosts[host.ip_address] = host
            
            deduplicated_hosts = list(unique_hosts.values())
            
            # Calculate deduplication stats
            original_count = len(normalized_hosts)
            final_count = len(deduplicated_hosts)
            deduplication_rate = ((original_count - final_count) / original_count * 100) if original_count > 0 else 0
            
            deduplication_stats = {
                "original_count": original_count,
                "final_count": final_count,
                "duplicates_removed": original_count - final_count,
                "deduplication_rate": round(deduplication_rate, 2)
            }
            
            # Store deduplicated data
            stored_deduplicated = mongodb_storage.store_deduplicated_hosts(
                deduplicated_hosts, deduplication_stats
            )
            
            logger.info(f"Month {month + 1}: {stored_qualys} Qualys + {stored_crowdstrike} CrowdStrike + {stored_tenable} Tenable = {stored_normalized} normalized = {stored_deduplicated} deduplicated (rate: {deduplication_rate:.1f}%)")
        
        print("✅ Synthetic data generation completed!")
        print(f"📊 Generated {months} months of historical data")
        print("📈 Next steps:")
        print("1. Run: python demo_visualizations.py")
        print("2. View time-series dashboards in charts/ directory")
        
    except Exception as e:
        print(f"❌ Data generation failed: {e}")
        logger.error(f"Data generation failed: {e}")
    
    finally:
        mongodb_storage.close()

if __name__ == "__main__":
    # Generate 6 months of data
    generate_synthetic_data(months=6, cleanup=True) 