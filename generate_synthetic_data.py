#!/usr/bin/env python3
"""
Generate synthetic historical data for time-series visualizations
"""

import yaml
import logging
import random
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any
import json

from src.storage.mongodb_storage import MongoDBStorage
from src.data_models.host import UnifiedHost

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

class SyntheticDataGenerator:
    """Generate realistic synthetic host data with trends over time"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Initialize MongoDB storage
        mongodb_config = config.get("mongodb", {})
        self.mongodb_storage = MongoDBStorage(
            connection_string=mongodb_config.get("connection_string", "mongodb://localhost:27017/"),
            database_name=mongodb_config.get("database_name", "armis_pipeline")
        )
        
        # OS distributions with realistic market shares
        self.os_distributions = {
            "Windows 10": 0.35,
            "Windows 11": 0.25,
            "Windows Server 2019": 0.15,
            "Windows Server 2022": 0.10,
            "Ubuntu 20.04": 0.05,
            "Ubuntu 22.04": 0.04,
            "CentOS 7": 0.03,
            "RHEL 8": 0.02,
            "macOS 12": 0.01
        }
        
        # Cloud providers with realistic distribution
        self.cloud_providers = {
            "AWS": 0.40,
            "Azure": 0.30,
            "GCP": 0.15,
            "On-Premise": 0.15
        }
        
        # Vendor-specific characteristics
        self.vendor_characteristics = {
            "qualys": {
                "os_bias": {"Windows 10": 0.4, "Windows 11": 0.3, "Windows Server 2019": 0.2, "Ubuntu 20.04": 0.1},
                "cloud_bias": {"AWS": 0.5, "Azure": 0.3, "GCP": 0.1, "On-Premise": 0.1},
                "base_hosts": 1500,
                "growth_rate": 0.02  # 2% monthly growth
            },
            "crowdstrike": {
                "os_bias": {"Windows 10": 0.35, "Windows 11": 0.25, "Windows Server 2022": 0.2, "Ubuntu 22.04": 0.15, "RHEL 8": 0.05},
                "cloud_bias": {"Azure": 0.4, "AWS": 0.3, "GCP": 0.2, "On-Premise": 0.1},
                "base_hosts": 1200,
                "growth_rate": 0.025  # 2.5% monthly growth
            },
            "tenable": {
                "os_bias": {"Windows 10": 0.3, "Windows 11": 0.25, "Windows Server 2019": 0.15, "Ubuntu 20.04": 0.15, "Ubuntu 22.04": 0.1, "CentOS 7": 0.05},
                "cloud_bias": {"AWS": 0.35, "Azure": 0.25, "GCP": 0.25, "On-Premise": 0.15},
                "base_hosts": 900,
                "growth_rate": 0.022  # 2.2% monthly growth
            }
        }
    
    def generate_host_id(self, vendor: str, index: int) -> str:
        """Generate realistic host IDs"""
        if vendor == "qualys":
            return f"QH-{index:06d}-{random.randint(1000, 9999)}"
        elif vendor == "crowdstrike":
            return f"CS-{index:06d}-{random.randint(1000, 9999)}"
        else:  # tenable
            return f"TN-{index:06d}-{random.randint(1000, 9999)}"
    
    def generate_ip_address(self) -> str:
        """Generate realistic IP addresses"""
        # Mix of private and public IPs
        if random.random() < 0.7:  # 70% private IPs
            if random.random() < 0.5:
                return f"192.168.{random.randint(1, 254)}.{random.randint(1, 254)}"
            else:
                return f"10.{random.randint(0, 255)}.{random.randint(1, 254)}.{random.randint(1, 254)}"
        else:  # 30% public IPs (simplified)
            return f"203.{random.randint(0, 255)}.{random.randint(1, 254)}.{random.randint(1, 254)}"
    
    def generate_hostname(self, vendor: str, index: int) -> str:
        """Generate realistic hostnames"""
        prefixes = ["SRV", "WS", "LAPTOP", "DESKTOP", "VM", "APP", "DB"]
        prefix = random.choice(prefixes)
        location = random.choice(["NYC", "LAX", "LON", "TOK", "SYD", "FRA"])
        return f"{prefix}-{location}-{index:03d}"
    
    def select_os(self, vendor: str) -> str:
        """Select OS based on vendor characteristics"""
        vendor_chars = self.vendor_characteristics[vendor]
        os_choices = list(vendor_chars["os_bias"].keys())
        os_weights = list(vendor_chars["os_bias"].values())
        return random.choices(os_choices, weights=os_weights)[0]
    
    def select_cloud_provider(self, vendor: str) -> str:
        """Select cloud provider based on vendor characteristics"""
        vendor_chars = self.vendor_characteristics[vendor]
        cloud_choices = list(vendor_chars["cloud_bias"].keys())
        cloud_weights = list(vendor_chars["cloud_bias"].values())
        return random.choices(cloud_choices, weights=cloud_weights)[0]
    
    def generate_timestamp(self, base_date: datetime, days_offset: int) -> datetime:
        """Generate realistic timestamp within a day"""
        target_date = base_date + timedelta(days=days_offset)
        # Add random time within the day
        target_date = target_date.replace(
            hour=random.randint(0, 23),
            minute=random.randint(0, 59),
            second=random.randint(0, 59)
        )
        return target_date
    
    def generate_hosts_for_date(self, date: datetime, vendor: str, host_count: int) -> List[Dict[str, Any]]:
        """Generate hosts for a specific date and vendor"""
        hosts: List[Dict[str, Any]] = []
        
        for i in range(host_count):
            # Generate base host data
            host_data = {
                "_id": self.generate_host_id(vendor, i),
                "ip_address": self.generate_ip_address(),
                "hostname": self.generate_hostname(vendor, i),
                "os_name": self.select_os(vendor),
                "os_version": f"{random.randint(1, 20)}.{random.randint(0, 9)}.{random.randint(0, 9999)}",
                "cloud_provider": self.select_cloud_provider(vendor),
                "vendor": vendor,
                "first_seen": self.generate_timestamp(date, -random.randint(1, 365)),  # Random first seen
                "last_seen": self.generate_timestamp(date, 0),  # Current date
                "status": random.choice(["active", "inactive", "maintenance"]),
                "location": random.choice(["US-East", "US-West", "EU-West", "AP-Southeast", "US-Central"]),
                "department": random.choice(["IT", "Engineering", "Sales", "Marketing", "Finance", "HR"]),
                "criticality": random.choice(["low", "medium", "high", "critical"])
            }
            
            hosts.append(host_data)
        
        return hosts
    
    def calculate_monthly_growth(self, base_count: int, growth_rate: float, months: int) -> List[int]:
        """Calculate host counts with monthly growth"""
        counts = []
        current_count = base_count
        
        for month in range(months):
            # Add some randomness to growth
            monthly_growth = growth_rate + random.uniform(-0.005, 0.005)
            current_count = int(current_count * (1 + monthly_growth))
            counts.append(current_count)
        
        return counts
    
    def generate_historical_data(self, months: int = 6) -> None:
        """Generate historical data for the specified number of months"""
        self.logger.info(f"Generating {months} months of synthetic historical data")
        
        # Calculate start date (months ago from today)
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=months * 30)
        
        # Calculate host counts with growth
        qualys_counts = self.calculate_monthly_growth(
            self.vendor_characteristics["qualys"]["base_hosts"],
            self.vendor_characteristics["qualys"]["growth_rate"],
            months
        )
        
        crowdstrike_counts = self.calculate_monthly_growth(
            self.vendor_characteristics["crowdstrike"]["base_hosts"],
            self.vendor_characteristics["crowdstrike"]["growth_rate"],
            months
        )
        
        tenable_counts = self.calculate_monthly_growth(
            self.vendor_characteristics["tenable"]["base_hosts"],
            self.vendor_characteristics["tenable"]["growth_rate"],
            months
        )
        
        # Generate data for each month
        for month in range(months):
            current_date = start_date + timedelta(days=month * 30)
            
            self.logger.info(f"Generating data for {current_date.strftime('%Y-%m')}")
            
            # Generate Qualys hosts
            qualys_hosts: List[Dict[str, Any]] = self.generate_hosts_for_date(
                current_date, "qualys", qualys_counts[month]
            )
            
            # Generate CrowdStrike hosts
            crowdstrike_hosts: List[Dict[str, Any]] = self.generate_hosts_for_date(
                current_date, "crowdstrike", crowdstrike_counts[month]
            )
            
            # Generate Tenable hosts
            tenable_hosts: List[Dict[str, Any]] = self.generate_hosts_for_date(
                current_date, "tenable", tenable_counts[month]
            )
            
            # Store raw data
            stored_qualys = self.mongodb_storage.store_raw_hosts("qualys", qualys_hosts)
            stored_crowdstrike = self.mongodb_storage.store_raw_hosts("crowdstrike", crowdstrike_hosts)
            stored_tenable = self.mongodb_storage.store_raw_hosts("tenable", tenable_hosts)
            
            # Create normalized hosts (simplified)
            normalized_hosts = []
            for host_data in qualys_hosts + crowdstrike_hosts + tenable_hosts:
                try:
                    # Create a simplified UnifiedHost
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
                    self.logger.warning(f"Failed to normalize host {host_data.get('_id', 'unknown')}: {e}")
            
            # Store normalized data
            stored_normalized = self.mongodb_storage.store_normalized_hosts(normalized_hosts)
            
            # Simulate deduplication (simplified - just take unique hosts by IP)
            unique_hosts = {}
            for host in normalized_hosts:
                if host.ip_address not in unique_hosts:
                    unique_hosts[host.ip_address] = host
                else:
                    # Merge hosts (simplified)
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
            stored_deduplicated = self.mongodb_storage.store_deduplicated_hosts(
                deduplicated_hosts, deduplication_stats
            )
            
            self.logger.info(f"Month {month + 1}: {stored_qualys} Qualys + {stored_crowdstrike} CrowdStrike + {stored_tenable} Tenable = {stored_normalized} normalized = {stored_deduplicated} deduplicated (rate: {deduplication_rate:.1f}%)")
        
        self.logger.info("Synthetic data generation completed!")
    
    def cleanup_old_data(self) -> None:
        """Remove existing data to start fresh"""
        self.logger.info("Cleaning up existing data...")
        
        if self.mongodb_storage.db is not None:
            # Clear all collections
            collections = [
                self.mongodb_storage.raw_hosts_collection,
                self.mongodb_storage.normalized_hosts_collection,
                self.mongodb_storage.deduplicated_hosts_collection,
                self.mongodb_storage.pipeline_runs_collection
            ]
            
            for collection in collections:
                self.mongodb_storage.db[collection].delete_many({})
                self.logger.info(f"Cleared collection: {collection}")
    
    def close(self):
        """Close MongoDB connection"""
        self.mongodb_storage.close()


def main():
    """Main function to generate synthetic data"""
    
    # Load configuration
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    # Initialize generator
    generator = SyntheticDataGenerator(config)
    
    try:
        print("🔧 Synthetic Data Generator")
        print("=" * 50)
        
        # Ask user for parameters
        months = input("Enter number of months to generate (default: 6): ").strip()
        months = int(months) if months.isdigit() else 6
        
        cleanup = input("Clean up existing data first? (y/N): ").strip().lower()
        if cleanup == 'y':
            generator.cleanup_old_data()
        
        print(f"\n📊 Generating {months} months of synthetic data...")
        generator.generate_historical_data(months)
        
        print("\n✅ Synthetic data generation completed!")
        print("\n📈 Next steps:")
        print("1. Run the pipeline: python main.py --run")
        print("2. Generate visualizations: python demo_visualizations.py")
        print("3. View time-series dashboards in the charts/ directory")
        
    except Exception as e:
        print(f"❌ Data generation failed: {e}")
        logging.error(f"Data generation failed: {e}")
    
    finally:
        generator.close()


if __name__ == "__main__":
    main() 