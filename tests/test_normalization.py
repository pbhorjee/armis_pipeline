"""
Unit tests for data normalization
"""

from datetime import datetime
from src.normalization import QualysNormalizer, CrowdStrikeNormalizer, TenableNormalizer


class TestQualysNormalizer:
    """Test Qualys data normalization"""
    
    def test_normalize_qualys_host(self):
        """Test Qualys host normalization"""
        # Sample Qualys host data
        qualys_data = {
            "_id": "test_id",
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
        normalized = QualysNormalizer.normalize(qualys_data)
        
        # Assertions
        assert normalized.id == "test_id"
        assert normalized.hostname == "test-host"
        assert normalized.ip_address == "192.168.1.1"
        assert normalized.mac_address == "00:11:22:33:44:55"
        assert normalized.os_name == "Ubuntu 20.04"
        assert normalized.os_version == "Ubuntu 20.04"
        assert normalized.vendor == "qualys"
        assert normalized.cloud_provider == "AWS"
        assert normalized.instance_id is None
        assert normalized.external_ip == "203.0.113.1"
    
    def test_normalize_qualys_host_minimal(self):
        """Test Qualys host normalization with minimal data"""
        qualys_data = {
            "_id": "test_id",
            "name": "test-host",
            "address": "192.168.1.1"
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
            "device_id": "test_id",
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
        normalized = CrowdStrikeNormalizer.normalize(crowdstrike_data)
        
        # Assertions
        assert normalized.id == "test_id"
        assert normalized.hostname == "test-host"
        assert normalized.ip_address == "192.168.1.1"
        assert normalized.mac_address == "00:11:22:33:44:55"
        assert normalized.os_name == "Linux"
        assert normalized.os_version == "Ubuntu 20.04"
        assert normalized.vendor == "crowdstrike"
        assert normalized.cloud_provider == "AWS"
        assert normalized.instance_id == "i-1234567890"
        assert normalized.external_ip == "203.0.113.1"
    
    def test_normalize_crowdstrike_host_minimal(self):
        """Test CrowdStrike host normalization with minimal data"""
        crowdstrike_data = {
            "device_id": "test_id",
            "hostname": "test-host",
            "local_ip": "192.168.1.1"
        }
        
        # Normalize
        normalized = CrowdStrikeNormalizer.normalize(crowdstrike_data)
        
        # Assertions
        assert normalized.id == "test_id"
        assert normalized.hostname == "test-host"
        assert normalized.ip_address == "192.168.1.1"
        assert normalized.vendor == "crowdstrike"


class TestTenableNormalizer:
    """Test Tenable data normalization"""
    
    def test_normalize_tenable_host(self):
        """Test Tenable host normalization"""
        # Sample Tenable host data
        tenable_data = {
            "id": "test_id",
            "hostname": "test-host",
            "ipv4": "192.168.1.1",
            "mac_address": "00:11:22:33:44:55",
            "operating_system": "Linux",
            "system_type": "Ubuntu 20.04",
            "first_seen": "2023-01-01T00:00:00Z",
            "last_seen": "2023-12-01T00:00:00Z",
            "aws_ec2_name": "AWS",
            "aws_ec2_instance_id": "i-1234567890",
            "public_ip": "203.0.113.1"
        }
        
        # Normalize
        normalized = TenableNormalizer.normalize(tenable_data)
        
        # Assertions
        assert normalized.id == "test_id"
        assert normalized.hostname == "test-host"
        assert normalized.ip_address == "192.168.1.1"
        assert normalized.mac_address == "00:11:22:33:44:55"
        assert normalized.os_name == "Linux"
        assert normalized.os_version == "Ubuntu 20.04"
        assert normalized.vendor == "tenable"
        assert normalized.cloud_provider == "AWS"
        assert normalized.instance_id == "i-1234567890"
        assert normalized.external_ip == "203.0.113.1"
    
    def test_normalize_tenable_host_minimal(self):
        """Test Tenable host normalization with minimal data"""
        tenable_data = {
            "id": "test_id",
            "hostname": "test-host",
            "ipv4": "192.168.1.1"
        }
        
        # Normalize
        normalized = TenableNormalizer.normalize(tenable_data)
        
        # Assertions
        assert normalized.id == "test_id"
        assert normalized.hostname == "test-host"
        assert normalized.ip_address == "192.168.1.1"
        assert normalized.vendor == "tenable"
    
    def test_normalize_tenable_host_fallback_fields(self):
        """Test Tenable host normalization with fallback field names"""
        tenable_data = {
            "_id": "test_id",
            "fqdn": "test-host.example.com",
            "private_ip": "10.0.0.1",
            "interfaces": [{"mac": "00:11:22:33:44:55"}],
            "os": "Windows",
            "os_version": "Windows 10",
            "created_at": "2023-01-01T00:00:00Z",
            "updated_at": "2023-12-01T00:00:00Z"
        }
        
        # Normalize
        normalized = TenableNormalizer.normalize(tenable_data)
        
        # Assertions
        assert normalized.id == "test_id"
        assert normalized.hostname == "test-host.example.com"
        assert normalized.ip_address == "10.0.0.1"
        assert normalized.mac_address == "00:11:22:33:44:55"
        assert normalized.os_name == "Windows"
        assert normalized.os_version == "Windows 10"
        assert normalized.vendor == "tenable" 