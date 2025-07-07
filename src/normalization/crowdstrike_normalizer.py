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
        
        host_id = str(host_data.get("_id", ""))
        hostname = host_data.get("name", "")
        ip_address = host_data.get("address", "")
        
        mac_address = CrowdStrikeNormalizer._extract_mac_address(host_data)
        
        os_name = host_data.get("os", "")
        os_version = host_data.get("os", "")
        
        first_seen = CrowdStrikeNormalizer._parse_timestamp(host_data.get("created"))
        last_seen = CrowdStrikeNormalizer._parse_timestamp(host_data.get("modified"))
        
        cloud_provider = host_data.get("cloudProvider", "")
        external_ip = CrowdStrikeNormalizer._extract_external_ip(host_data)
        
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
            instance_id=None,
            raw_data=host_data
        )
    
    @staticmethod
    def _extract_mac_address(host_data: Dict[str, Any]) -> Optional[str]:
        """Extract MAC address from network interface data"""
        network_interface = host_data.get("networkInterface", {})
        if isinstance(network_interface, dict) and "list" in network_interface:
            for interface in network_interface["list"]:
                if "HostAssetInterface" in interface:
                    mac = interface["HostAssetInterface"].get("macAddress")
                    if mac:
                        return mac
        return None
    
    @staticmethod
    def _extract_external_ip(host_data: Dict[str, Any]) -> Optional[str]:
        """Extract external IP from network interface data"""
        network_interface = host_data.get("networkInterface", {})
        if isinstance(network_interface, dict) and "list" in network_interface:
            for interface in network_interface["list"]:
                if "HostAssetInterface" in interface:
                    ip = interface["HostAssetInterface"].get("address")
                    if ip and not ip.startswith(("10.", "172.", "192.168.")):
                        return ip
        return None
    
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