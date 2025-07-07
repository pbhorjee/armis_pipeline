"""
CrowdStrike API client for fetching host data
"""

from typing import Dict, List, Any
from .base_client import BaseAPIClient


class CrowdStrikeClient(BaseAPIClient):
    """Client for fetching host data from CrowdStrike API"""
    
    def get_hosts(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Fetch hosts from CrowdStrike API"""
        endpoint = f"hosts/get?skip={skip}&limit={limit}"
        
        try:
            response = self._make_request("POST", endpoint)
            return response if isinstance(response, list) else []
            
        except Exception as e:
            self.logger.error(f"Failed to fetch CrowdStrike hosts: {e}")
            return [] 