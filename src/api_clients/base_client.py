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

from ..storage.pagination_state import PaginationStateManager


class BaseAPIClient(ABC):
    """Base class for API clients with common functionality"""
    
    def __init__(self, base_url: str, token: str, timeout: int = 30, retry_attempts: int = 3,
                 api_name: str = "unknown", enable_pagination_state: bool = True):
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.timeout = timeout
        self.retry_attempts = retry_attempts
        self.api_name = api_name
        self.enable_pagination_state = enable_pagination_state
        self.logger = logging.getLogger(self.__class__.__name__)
        
        
        self.pagination_manager: Optional[PaginationStateManager] = None
        if enable_pagination_state:
            try:
                self.pagination_manager = PaginationStateManager()
                self.logger.info(f"Pagination state management enabled for {api_name}")
            except Exception as e:
                self.logger.warning(f"Failed to initialize pagination state manager: {e}")
                self.pagination_manager = None
        
        
        self.session = requests.Session()
        retry_strategy = Retry(
            total=retry_attempts,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        
    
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
    
    def get_all_hosts(self, batch_size: int = 100, resume_from_last: bool = True) -> List[Dict[str, Any]]:
        """
        Fetch all hosts using pagination with state management
        
        Args:
            batch_size: Number of hosts to fetch per batch
            resume_from_last: Whether to resume from the last known skip position
            
        Returns:
            List of all hosts fetched
        """
        all_hosts = []
        
        # Get starting skip position
        if resume_from_last and self.pagination_manager:
            skip = self.pagination_manager.get_last_skip(self.api_name)
            self.logger.info(f"Resuming {self.api_name} from skip={skip}")
        else:
            skip = 0
            self.logger.info(f"Starting {self.api_name} from skip=0")
        
        total_fetched = 0
        
        while True:
            batch = self.get_hosts(skip=skip, limit=batch_size)
            if not batch:
                break
                
            all_hosts.extend(batch)
            batch_size_actual = len(batch)
            total_fetched += batch_size_actual
            skip += batch_size_actual
            
            # Update pagination state
            if self.pagination_manager:
                self.pagination_manager.update_skip(
                    api_name=self.api_name,
                    skip=skip,
                    total_fetched=total_fetched,
                    batch_size=batch_size_actual
                )
            
            # Rate limiting
            time.sleep(0.1)
        
        self.logger.info(f"Fetched {len(all_hosts)} total hosts from {self.api_name}")
        return all_hosts
    
    def reset_pagination_state(self) -> None:
        """Reset the pagination state for this API"""
        if self.pagination_manager:
            self.pagination_manager.reset_skip(self.api_name)
            self.logger.info(f"Reset pagination state for {self.api_name}")
    
    def get_pagination_stats(self) -> Dict[str, Any]:
        """Get pagination statistics for this API"""
        if self.pagination_manager:
            return self.pagination_manager.get_pagination_stats()
        return {"error": "Pagination state management not enabled"}
    
    def close(self) -> None:
        """Close the API client and pagination state manager"""
        if self.pagination_manager:
            self.pagination_manager.close()
        if hasattr(self, 'session'):
            self.session.close() 