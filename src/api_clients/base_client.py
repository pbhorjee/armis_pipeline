"""
Base API client with common functionality for all vendor clients
"""

import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class BaseAPIClient(ABC):
    """Base class for API clients with common functionality"""
    
    def __init__(self, base_url: str, token: str, timeout: int = 30, retry_attempts: int = 3):
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.timeout = timeout
        self.retry_attempts = retry_attempts
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Configure session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=retry_attempts,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Set default headers
        self.session.headers.update({
            'accept': 'application/json',
            'token': token
        })
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make HTTP request with error handling and logging"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        try:
            self.logger.info(f"Making {method} request to {url}")
            response = self.session.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            )
            response.raise_for_status()
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request failed: {e}")
            raise
    
    @abstractmethod
    def get_hosts(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Fetch hosts from the API"""
        pass
    
    def get_all_hosts(self, batch_size: int = 100) -> List[Dict[str, Any]]:
        """Fetch all hosts using pagination"""
        all_hosts = []
        skip = 0
        
        while True:
            batch = self.get_hosts(skip=skip, limit=batch_size)
            if not batch:
                break
                
            all_hosts.extend(batch)
            skip += len(batch)
            
            # Rate limiting
            time.sleep(0.1)
        
        self.logger.info(f"Fetched {len(all_hosts)} total hosts")
        return all_hosts 