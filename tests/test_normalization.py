"""
Unit tests for data normalization
"""

from datetime import datetime
from src.normalization import QualysNormalizer, CrowdStrikeNormalizer


class TestQualysNormalizer:
    """Test Qualys data normalization"""
    
    def test_normalize_qualys_host(self):
        """Test Qualys host normalization"""
        # Sample Qualys host data
        qualys_data = {
            "_id": "test_id",
            "hostname": "test-host",
            "local_ip": "192.168.1.1",
            "mac_address": "00:11:22:33:44:55",
            "platform_name": "Linux",
            "os_version": "Ubuntu 20.04",
            "first_seen": "2023-01-01T00:00:00Z",
            "last_seen": "2023-12-01T00:00:00Z",
            "service_provider": "AWS",
            "instance_id": "i-1234567890",
            "external_ip": "203.0.113.1"
        }
        
        # Normalize
        normalized = QualysNormalizer.normalize(qualys_data)
        
        # Assertions
        assert normalized.id == "test_id"
        assert normalized.hostname == "test-host"
        assert normalized.ip_address == "192.168.1.1"
        assert normalized.mac_address == "00:11:22:33:44:55"
        assert normalized.os_name == "Linux"
        assert normalized.os_version == "Ubuntu 20.04"
        assert normalized.vendor == "qualys"
        assert normalized.cloud_provider == "AWS"
        assert normalized.instance_id == "i-1234567890"
        assert normalized.external_ip == "203.0.113.1"
    
    def test_normalize_qualys_host_minimal(self):
        """Test Qualys host normalization with minimal data"""
        qualys_data = {
            "_id": "test_id",
            "hostname": "test-host",
            "local_ip": "192.168.1.1"
        }
        
        # Normalize
        normalized = QualysNormalizer.normalize(qualys_data)
        
        # Assertions
        assert normalized.id == "test_id"
        assert normalized.hostname == "test-host"
        assert normalized.ip_address == "192.168.1.1"
        assert normalized.vendor == "qualys"


class TestCrowdStrikeNormalizer:
    """Test CrowdStrike data normalization"""
    
    def test_normalize_crowdstrike_host(self):
        """Test CrowdStrike host normalization"""
        # Sample CrowdStrike host data
        crowdstrike_data = {
            "_id": 12345,
            "name": "test-host",
            "address": "192.168.1.1",
            "os": "Ubuntu 20.04",
            "created": "2023-01-01T00:00:00Z",
            "modified": "2023-12-01T00:00:00Z",
            "cloudProvider": "AWS",
            "networkInterface": {
                "list": [
                    {
                        "HostAssetInterface": {
                            "macAddress": "00:11:22:33:44:55",
                            "address": "192.168.1.1"
                        }
                    },
                    {
                        "HostAssetInterface": {
                            "address": "203.0.113.1"
                        }
                    }
                ]
            }
        }
        
        # Normalize
        normalized = CrowdStrikeNormalizer.normalize(crowdstrike_data)
        
        # Assertions
        assert normalized.id == "12345"
        assert normalized.hostname == "test-host"
        assert normalized.ip_address == "192.168.1.1"
        assert normalized.mac_address == "00:11:22:33:44:55"
        assert normalized.os_name == "Ubuntu 20.04"
        assert normalized.os_version == "Ubuntu 20.04"
        assert normalized.vendor == "crowdstrike"
        assert normalized.cloud_provider == "AWS"
        assert normalized.external_ip == "203.0.113.1"
    
    def test_normalize_crowdstrike_host_minimal(self):
        """Test CrowdStrike host normalization with minimal data"""
        crowdstrike_data = {
            "_id": 12345,
            "name": "test-host",
            "address": "192.168.1.1"
        }
        
        # Normalize
        normalized = CrowdStrikeNormalizer.normalize(crowdstrike_data)
        
        # Assertions
        assert normalized.id == "12345"
        assert normalized.hostname == "test-host"
        assert normalized.ip_address == "192.168.1.1"
        assert normalized.vendor == "crowdstrike" 