"""
CrowdStrike host data normalizer
"""

from datetime import datetime, timezone
from typing import Dict, Any, Optional
from ..data_models.host import UnifiedHost


class CrowdStrikeNormalizer:
    """Normalizes CrowdStrike host data to unified schema"""
    
    @staticmethod
    def normalize(host_data: Dict[str, Any]) -> UnifiedHost:
        """Convert CrowdStrike host data to unified format"""
        
        host_id = str(host_data.get("device_id", ""))
        hostname = host_data.get("hostname", "")
        ip_address = host_data.get("local_ip", "")
        mac_address = host_data.get("mac_address", "")
        
        os_name = host_data.get("platform_name", "")
        os_version = host_data.get("os_version", "")
        
        first_seen = CrowdStrikeNormalizer._parse_timestamp(host_data.get("first_seen"))
        last_seen = CrowdStrikeNormalizer._parse_timestamp(host_data.get("last_seen"))
        
        cloud_provider = host_data.get("service_provider", "")
        instance_id = host_data.get("instance_id", "")
        external_ip = host_data.get("external_ip", "")
        
        return UnifiedHost(
            id=host_id,
            hostname=hostname,
            ip_address=ip_address,
            mac_address=mac_address,
            os_name=os_name,
            os_version=os_version,
            first_seen=first_seen,
            last_seen=last_seen,
            vendor="crowdstrike",
            external_ip=external_ip,
            cloud_provider=cloud_provider,
            instance_id=instance_id,
            raw_data=host_data
        )
    
    @staticmethod
    def _parse_timestamp(timestamp_str: Optional[str]) -> datetime:
        """Parse timestamp string to datetime object"""
        if not timestamp_str:
            return datetime.now(timezone.utc)
        
        try:
            if timestamp_str.endswith('Z'):
                return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            else:
                return datetime.fromisoformat(timestamp_str)
        except ValueError:
            return datetime.now(timezone.utc) 