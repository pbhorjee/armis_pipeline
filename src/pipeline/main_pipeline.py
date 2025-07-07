"""
Main data pipeline orchestrating the entire host data processing workflow
"""

import logging
import os
from datetime import datetime
from typing import List, Dict, Any
from ..api_clients import QualysClient, CrowdStrikeClient
from ..normalization import QualysNormalizer, CrowdStrikeNormalizer
from ..deduplication import HostDeduplicator
from ..visualization import ChartGenerator
from ..data_models.host import UnifiedHost


class DataPipeline:
    """Main data pipeline orchestrating the entire workflow"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Initialize components
        self.qualys_client = QualysClient(
            base_url=config["api"]["qualys"]["base_url"],
            token=config["api"]["qualys"]["token"],
            timeout=config["api"]["qualys"]["timeout"],
            retry_attempts=config["api"]["qualys"]["retry_attempts"]
        )
        
        self.crowdstrike_client = CrowdStrikeClient(
            base_url=config["api"]["crowdstrike"]["base_url"],
            token=config["api"]["crowdstrike"]["token"],
            timeout=config["api"]["crowdstrike"]["timeout"],
            retry_attempts=config["api"]["crowdstrike"]["retry_attempts"]
        )
        
        self.deduplicator = HostDeduplicator(
            threshold=config["pipeline"]["deduplication_threshold"]
        )
        
        self.chart_generator = ChartGenerator(
            charts_dir=config["visualization"]["charts_dir"]
        )
        
        self.qualys_normalizer = QualysNormalizer()
        self.crowdstrike_normalizer = CrowdStrikeNormalizer()
    
    def run(self) -> Dict[str, Any]:
        """Run the complete data pipeline"""
        self.logger.info("Starting data pipeline execution")
        
        try:
            # Step 1: Fetch data from APIs
            self.logger.info("Step 1: Fetching data from APIs")
            qualys_hosts = self.qualys_client.get_all_hosts(
                batch_size=self.config["pipeline"]["batch_size"]
            )
            crowdstrike_hosts = self.crowdstrike_client.get_all_hosts(
                batch_size=self.config["pipeline"]["batch_size"]
            )
            
            self.logger.info(f"Fetched {len(qualys_hosts)} Qualys hosts")
            self.logger.info(f"Fetched {len(crowdstrike_hosts)} CrowdStrike hosts")
            
            # Step 2: Normalize data
            self.logger.info("Step 2: Normalizing data")
            normalized_hosts = []
            
            for host_data in qualys_hosts:
                try:
                    normalized_host = self.qualys_normalizer.normalize(host_data)
                    normalized_hosts.append(normalized_host)
                except Exception as e:
                    self.logger.error(f"Failed to normalize Qualys host {host_data.get('_id', 'unknown')}: {e}")
            
            for host_data in crowdstrike_hosts:
                try:
                    normalized_host = self.crowdstrike_normalizer.normalize(host_data)
                    normalized_hosts.append(normalized_host)
                except Exception as e:
                    self.logger.error(f"Failed to normalize CrowdStrike host {host_data.get('_id', 'unknown')}: {e}")
            
            self.logger.info(f"Normalized {len(normalized_hosts)} hosts")
            
            # Step 3: Deduplicate hosts
            self.logger.info("Step 3: Deduplicating hosts")
            deduplication_stats = self.deduplicator.get_duplication_stats(normalized_hosts)
            deduplicated_hosts = self.deduplicator.deduplicate_hosts(normalized_hosts)
            
            self.logger.info(f"Deduplication stats: {deduplication_stats}")
            
            # Step 4: Generate visualizations
            self.logger.info("Step 4: Generating visualizations")
            chart_files = self.chart_generator.generate_all_charts(deduplicated_hosts)
            
            self.logger.info(f"Generated charts: {list(chart_files.keys())}")
            
            # Step 5: Prepare results
            results = {
                "pipeline_status": "completed",
                "raw_data": {
                    "qualys_hosts": len(qualys_hosts),
                    "crowdstrike_hosts": len(crowdstrike_hosts)
                },
                "normalized_hosts": len(normalized_hosts),
                "deduplication_stats": deduplication_stats,
                "final_hosts": len(deduplicated_hosts),
                "charts_generated": chart_files,
                "timestamp": str(datetime.now())
            }
            
            self.logger.info("Data pipeline completed successfully")
            return results
            
        except Exception as e:
            self.logger.error(f"Pipeline execution failed: {e}")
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