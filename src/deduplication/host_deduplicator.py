"""
Host deduplication logic for identifying and merging duplicate hosts
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from difflib import SequenceMatcher
from ..data_models.host import UnifiedHost, DeduplicationResult


class HostDeduplicator:
    """Identifies and merges duplicate hosts from different sources"""
    
    def __init__(self, threshold: float = 0.9):
        self.threshold = threshold
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def deduplicate_hosts(self, hosts: List[UnifiedHost]) -> List[UnifiedHost]:
        """Deduplicate a list of hosts and return unique hosts"""
        if not hosts:
            return []
        
        groups = self._group_potential_duplicates(hosts)
        
        deduplicated_hosts = []
        for group in groups:
            if len(group) == 1:
                deduplicated_hosts.append(group[0])
            else:
                merged_host = self._merge_host_group(group)
                deduplicated_hosts.append(merged_host)
        
        self.logger.info(f"Deduplicated {len(hosts)} hosts to {len(deduplicated_hosts)} unique hosts")
        return deduplicated_hosts
    
    def _group_potential_duplicates(self, hosts: List[UnifiedHost]) -> List[List[UnifiedHost]]:
        """Group hosts that are potential duplicates"""
        groups = []
        processed = set()
        
        for i, host in enumerate(hosts):
            if i in processed:
                continue
            
            group = [host]
            processed.add(i)
            
            for j, other_host in enumerate(hosts[i+1:], i+1):
                if j in processed:
                    continue
                
                if self._are_hosts_duplicates(host, other_host):
                    group.append(other_host)
                    processed.add(j)
            
            groups.append(group)
        
        return groups
    
    def _are_hosts_duplicates(self, host1: UnifiedHost, host2: UnifiedHost) -> bool:
        """Check if two hosts are duplicates based on various criteria"""
        
        if host1.ip_address and host2.ip_address and host1.ip_address == host2.ip_address:
            return True
        
        if (host1.mac_address and host2.mac_address and 
            host1.mac_address.lower() == host2.mac_address.lower()):
            return True
        
        if (host1.instance_id and host2.instance_id and 
            host1.instance_id == host2.instance_id):
            return True
        
        if self._similar_hostnames(host1.hostname, host2.hostname):
            return True
        
        if (host1.cloud_provider and host2.cloud_provider and 
            host1.cloud_provider == host2.cloud_provider and
            host1.external_ip and host2.external_ip and
            host1.external_ip == host2.external_ip):
            return True
        
        return False
    
    def _similar_hostnames(self, hostname1: str, hostname2: str) -> bool:
        """Check if hostnames are similar using string similarity"""
        if not hostname1 or not hostname2:
            return False
        
        if hostname1.lower() == hostname2.lower():
            return True
        
        similarity = SequenceMatcher(None, hostname1.lower(), hostname2.lower()).ratio()
        return similarity >= self.threshold
    
    def _merge_host_group(self, hosts: List[UnifiedHost]) -> UnifiedHost:
        """Merge a group of duplicate hosts into a single host"""
        if len(hosts) == 1:
            return hosts[0]
        
        base_host = hosts[0]
        
        merged_data = base_host.raw_data.copy()
        
        first_seen = min(host.first_seen for host in hosts)
        last_seen = max(host.last_seen for host in hosts)
        
        vendors = sorted(list(set(host.vendor for host in hosts)))
        vendor = "+".join(vendors) if len(vendors) > 1 else vendors[0]
        
        merged_host = UnifiedHost(
            id=base_host.id,
            hostname=base_host.hostname,
            ip_address=base_host.ip_address,
            mac_address=base_host.mac_address,
            os_name=base_host.os_name,
            os_version=base_host.os_version,
            first_seen=first_seen,
            last_seen=last_seen,
            vendor=vendor,
            external_ip=base_host.external_ip,
            cloud_provider=base_host.cloud_provider,
            instance_id=base_host.instance_id,
            raw_data=merged_data
        )
        
        self.logger.info(f"Merged {len(hosts)} hosts: {[h.id for h in hosts]}")
        return merged_host
    
    def get_duplication_stats(self, hosts: List[UnifiedHost]) -> Dict[str, float]:
        """Get statistics about host duplication"""
        total_hosts = len(hosts)
        deduplicated_hosts = self.deduplicate_hosts(hosts)
        unique_hosts = len(deduplicated_hosts)
        duplicates = total_hosts - unique_hosts
        
        return {
            "total_hosts": float(total_hosts),
            "unique_hosts": float(unique_hosts),
            "duplicate_hosts": float(duplicates),
            "duplication_rate": round(duplicates / total_hosts * 100, 2) if total_hosts > 0 else 0.0
        } 