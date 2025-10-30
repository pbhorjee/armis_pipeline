"""
CrowdStrike API client for fetching host data
"""

from typing import Dict, List, Any
from .base_client import BaseAPIClient


class CrowdStrikeClient(BaseAPIClient):
    """Client for fetching host data from CrowdStrike API"""
    
    def __init__(self, base_url: str, token: str, timeout: int = 30, retry_attempts: int = 3):
        super().__init__(base_url, token, timeout, retry_attempts, api_name="crowdstrike")
    
    def get_hosts(self, skip: int = 0, limit: int = 2) -> List[Dict[str, Any]]:
        """Fetch hosts from CrowdStrike API"""
        endpoint = f"hosts/get?skip={skip}&limit={limit}"
        
        response = self._make_request("POST", endpoint)
        if not isinstance(response, list):
            self.logger.warning("CrowdStrike API: unexpected response schema, expected list")
            return []
        return response
    
    def get_hosts_with_validation(self, skip: int = 0, limit: int = 2) -> List[Dict[str, Any]]:
        """
        Fetch hosts from CrowdStrike API with parameter validation
        
        Args:
            skip: Number of records to skip (0-7)
            limit: Number of records to fetch (1-2)
            
        Returns:
            List of host dictionaries
        """
        return self._validate_and_get_hosts(skip=skip, limit=limit) 