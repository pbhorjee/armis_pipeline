"""
Tenable host data normalizer
"""

from datetime import datetime, timezone
from typing import Dict, Any, Optional
from ..data_models.host import UnifiedHost


class TenableNormalizer:
    """Normalizes Tenable host data to unified schema"""
    
    @staticmethod
    def normalize(host_data: Dict[str, Any]) -> UnifiedHost:
        """Convert Tenable host data to unified format"""
        
        # Tenable field mappings - using common Tenable.io field names
        host_id = str(host_data.get("id", host_data.get("_id", "")))
        hostname = host_data.get("hostname", host_data.get("fqdn", ""))
        
        # Tenable often has multiple IPs, use the first private IP or main IP
        ip_address = TenableNormalizer._extract_ip_address(host_data)
        mac_address = TenableNormalizer._extract_mac_address(host_data)
        
        # OS information
        os_name = host_data.get("operating_system", host_data.get("os", ""))
        os_version = host_data.get("system_type", host_data.get("os_version", ""))
        
        # Timestamps
        first_seen = TenableNormalizer._parse_timestamp(host_data.get("first_seen", host_data.get("created_at")))
        last_seen = TenableNormalizer._parse_timestamp(host_data.get("last_seen", host_data.get("updated_at")))
        
        # Cloud information
        cloud_provider = host_data.get("aws_ec2_name", "")
        if not cloud_provider:
            # Try to infer from other cloud fields
            if host_data.get("aws_ec2_instance_id"):
                cloud_provider = "AWS"
            elif host_data.get("azure_vm_id"):
                cloud_provider = "Azure"
            elif host_data.get("gcp_instance_id"):
                cloud_provider = "GCP"
        
        instance_id = (host_data.get("aws_ec2_instance_id") or 
                      host_data.get("azure_vm_id") or 
                      host_data.get("gcp_instance_id") or "")
        
        external_ip = TenableNormalizer._extract_external_ip(host_data)
        
        return UnifiedHost(
            id=host_id,
            hostname=hostname,
            ip_address=ip_address,
            mac_address=mac_address,
            os_name=os_name,
            os_version=os_version,
            first_seen=first_seen,
            last_seen=last_seen,
            vendor="tenable",
            external_ip=external_ip,
            cloud_provider=cloud_provider,
            instance_id=instance_id,
            raw_data=host_data
        )
    
    @staticmethod
    def _extract_ip_address(host_data: Dict[str, Any]) -> str:
        """Extract primary IP address from Tenable host data"""
        # Try various IP fields that Tenable might use
        ip_fields = ["ipv4", "private_ip", "ip_address", "host_ip"]
        
        for field in ip_fields:
            ip = host_data.get(field)
            if ip:
                # If it's a list, get the first one
                if isinstance(ip, list) and ip:
                    return str(ip[0])
                return str(ip)
        
        # Fallback to empty string if no IP found
        return ""
    
    @staticmethod
    def _extract_mac_address(host_data: Dict[str, Any]) -> Optional[str]:
        """Extract MAC address from Tenable host data"""
        mac_fields = ["mac_address", "network_interface_mac", "interfaces"]
        
        for field in mac_fields:
            mac_data = host_data.get(field)
            if mac_data:
                if isinstance(mac_data, list) and mac_data:
                    # Look for MAC in network interfaces
                    for interface in mac_data:
                        if isinstance(interface, dict) and interface.get("mac"):
                            return interface["mac"]
                elif isinstance(mac_data, str):
                    return mac_data
        
        return None
    
    @staticmethod
    def _extract_external_ip(host_data: Dict[str, Any]) -> Optional[str]:
        """Extract external/public IP address from Tenable host data"""
        external_fields = ["public_ip", "external_ip", "wan_ip"]
        
        for field in external_fields:
            external_ip = host_data.get(field)
            if external_ip:
                if isinstance(external_ip, list) and external_ip:
                    return str(external_ip[0])
                return str(external_ip)
        
        return None
    
    @staticmethod
    def _parse_timestamp(timestamp_str: Optional[str]) -> datetime:
        """Parse timestamp string to datetime object"""
        if not timestamp_str:
            return datetime.now(timezone.utc)
        
        try:
            # Handle various timestamp formats
            if isinstance(timestamp_str, (int, float)):
                # Unix timestamp
                return datetime.fromtimestamp(timestamp_str, tz=timezone.utc)
            elif isinstance(timestamp_str, str):
                if timestamp_str.endswith('Z'):
                    return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                elif '+' in timestamp_str or timestamp_str.endswith('UTC'):
                    return datetime.fromisoformat(timestamp_str.replace('UTC', '+00:00'))
                else:
                    return datetime.fromisoformat(timestamp_str)
        except (ValueError, TypeError):
            return datetime.now(timezone.utc) 