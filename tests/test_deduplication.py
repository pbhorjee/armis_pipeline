"""
Unit tests for host deduplication
"""

from datetime import datetime
from src.deduplication import HostDeduplicator
from src.data_models.host import UnifiedHost


class TestHostDeduplicator:
    """Test host deduplication logic"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.deduplicator = HostDeduplicator(threshold=0.9)
    
    def test_deduplicate_exact_ip_match(self):
        """Test deduplication with exact IP match"""
        # Create duplicate hosts with same IP
        host1 = UnifiedHost(
            id="1",
            hostname="host1",
            ip_address="192.168.1.1",
            os_name="Linux",
            os_version="Ubuntu 20.04",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="qualys",
            raw_data={}
        )
        
        host2 = UnifiedHost(
            id="2",
            hostname="host2",
            ip_address="192.168.1.1",  # Same IP
            os_name="Linux",
            os_version="Ubuntu 20.04",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="crowdstrike",
            raw_data={}
        )
        
        hosts = [host1, host2]
        deduplicated = self.deduplicator.deduplicate_hosts(hosts)
        
        assert len(deduplicated) == 1
        assert deduplicated[0].vendor == "crowdstrike+qualys"
    
    def test_deduplicate_mac_match(self):
        """Test deduplication with MAC address match"""
        # Create duplicate hosts with same MAC
        host1 = UnifiedHost(
            id="1",
            hostname="host1",
            ip_address="192.168.1.1",
            mac_address="00:11:22:33:44:55",
            os_name="Linux",
            os_version="Ubuntu 20.04",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="qualys",
            raw_data={}
        )
        
        host2 = UnifiedHost(
            id="2",
            hostname="host2",
            ip_address="192.168.1.2",
            mac_address="00:11:22:33:44:55",  # Same MAC
            os_name="Linux",
            os_version="Ubuntu 20.04",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="crowdstrike",
            raw_data={}
        )
        
        hosts = [host1, host2]
        deduplicated = self.deduplicator.deduplicate_hosts(hosts)
        
        assert len(deduplicated) == 1
        assert deduplicated[0].vendor == "crowdstrike+qualys"
    
    def test_deduplicate_similar_hostnames(self):
        """Test deduplication with similar hostnames"""
        # Create hosts with similar hostnames
        host1 = UnifiedHost(
            id="1",
            hostname="web-server-01",
            ip_address="192.168.1.1",
            os_name="Linux",
            os_version="Ubuntu 20.04",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="qualys",
            raw_data={}
        )
        
        host2 = UnifiedHost(
            id="2",
            hostname="web-server-01",  # Exact match
            ip_address="192.168.1.2",
            os_name="Linux",
            os_version="Ubuntu 20.04",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="crowdstrike",
            raw_data={}
        )
        
        hosts = [host1, host2]
        deduplicated = self.deduplicator.deduplicate_hosts(hosts)
        
        assert len(deduplicated) == 1
    
    def test_no_duplicates(self):
        """Test when no duplicates exist"""
        host1 = UnifiedHost(
            id="1",
            hostname="host1",
            ip_address="192.168.1.1",
            os_name="Linux",
            os_version="Ubuntu 20.04",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="qualys",
            raw_data={}
        )
        
        host2 = UnifiedHost(
            id="2",
            hostname="host2",
            ip_address="192.168.1.2",
            os_name="Windows",
            os_version="Windows 10",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="crowdstrike",
            raw_data={}
        )
        
        hosts = [host1, host2]
        deduplicated = self.deduplicator.deduplicate_hosts(hosts)
        
        assert len(deduplicated) == 2
    
    def test_get_duplication_stats(self):
        """Test duplication statistics"""
        # Create some duplicate hosts
        host1 = UnifiedHost(
            id="1",
            hostname="host1",
            ip_address="192.168.1.1",
            os_name="Linux",
            os_version="Ubuntu 20.04",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="qualys",
            raw_data={}
        )
        
        host2 = UnifiedHost(
            id="2",
            hostname="host2",
            ip_address="192.168.1.1",  # Same IP
            os_name="Linux",
            os_version="Ubuntu 20.04",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            vendor="crowdstrike",
            raw_data={}
        )
        
        hosts = [host1, host2]
        stats = self.deduplicator.get_duplication_stats(hosts)
        
        assert stats["total_hosts"] == 2.0
        assert stats["unique_hosts"] == 1.0
        assert stats["duplicate_hosts"] == 1.0
        assert stats["duplication_rate"] == 50.0 