"""
Unit tests for API clients
"""

import pytest
from unittest.mock import Mock, patch
from src.api_clients import QualysClient, CrowdStrikeClient


class TestQualysClient:
    """Test Qualys API client"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.client = QualysClient(
            base_url="https://api.test.com",
            token="test_token"
        )
    
    @patch('src.api_clients.base_client.requests.Session')
    def test_get_hosts_success(self, mock_session):
        """Test successful host fetching"""
        # Mock response
        mock_response = Mock()
        mock_response.json.return_value = [
            {"_id": "1", "hostname": "test1"},
            {"_id": "2", "hostname": "test2"}
        ]
        mock_response.raise_for_status.return_value = None
        mock_session.return_value.request.return_value = mock_response
        
        # Test
        hosts = self.client.get_hosts(skip=0, limit=2)
        
        assert len(hosts) == 2
        assert hosts[0]["_id"] == "1"
        assert hosts[1]["_id"] == "2"
    
    @patch('src.api_clients.base_client.requests.Session')
    def test_get_hosts_empty_response(self, mock_session):
        """Test empty response handling"""
        # Mock response
        mock_response = Mock()
        mock_response.json.return_value = []
        mock_response.raise_for_status.return_value = None
        mock_session.return_value.request.return_value = mock_response
        
        # Test
        hosts = self.client.get_hosts()
        
        assert hosts == []


class TestCrowdStrikeClient:
    """Test CrowdStrike API client"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.client = CrowdStrikeClient(
            base_url="https://api.test.com",
            token="test_token"
        )
    
    @patch('src.api_clients.base_client.requests.Session')
    def test_get_hosts_success(self, mock_session):
        """Test successful host fetching"""
        # Mock response
        mock_response = Mock()
        mock_response.json.return_value = [
            {"_id": 1, "name": "test1"},
            {"_id": 2, "name": "test2"}
        ]
        mock_response.raise_for_status.return_value = None
        mock_session.return_value.request.return_value = mock_response
        
        # Test
        hosts = self.client.get_hosts(skip=0, limit=2)
        
        assert len(hosts) == 2
        assert hosts[0]["_id"] == 1
        assert hosts[1]["_id"] == 2 