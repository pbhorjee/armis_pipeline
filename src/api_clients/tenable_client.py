"""
Tenable API client for fetching host data
"""

from typing import Dict, List, Any, Optional
import time
import logging
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ..storage.pagination_state import TenablePaginationStateManager
from .errors import APIValidationError, APIParameterError, parse_api_error_response


class TenableClient:
    """Client for fetching host data from Tenable API using cursor-based pagination"""
    
    def __init__(self, base_url: str, token: str, timeout: int = 30, retry_attempts: int = 3,
                 api_name: str = "tenable", enable_pagination_state: bool = True):
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.timeout = timeout
        self.retry_attempts = retry_attempts
        self.api_name = api_name
        self.enable_pagination_state = enable_pagination_state
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Tenable uses cursor-based pagination
        self.pagination_manager: Optional[TenablePaginationStateManager] = None
        if enable_pagination_state:
            try:
                self.pagination_manager = TenablePaginationStateManager()
                self.logger.info(f"Tenable cursor pagination state management enabled for {api_name}")
            except Exception as e:
                self.logger.warning(f"Failed to initialize Tenable pagination state manager: {e}")
                self.pagination_manager = None
        
        # Setup HTTP session with retries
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
        
        # Add token header if not already present
        headers = kwargs.get('headers', {})
        if 'Authorization' not in headers and self.token:
            headers['Authorization'] = f"Bearer {self.token}"
            kwargs['headers'] = headers
        
        try:
            self.logger.info(f"Making {method} request to {url}")
            response = self.session.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            )
            
            # Handle specific error responses from mock APIs
            if response.status_code in [400, 500]:
                try:
                    error_data = response.json()
                    if "error" in error_data:
                        errors = parse_api_error_response(error_data)
                        if errors:
                            raise APIValidationError(
                                f"API validation error: {response.status_code}",
                                errors,
                                response.status_code
                            )
                except ValueError:
                    # Not JSON, fall through to standard error handling
                    pass
            
            response.raise_for_status()
            return response.json()
            
        except APIValidationError:
            # Re-raise our custom validation errors
            raise
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request failed: {e}")
            raise
    
    def get_hosts(self, cursor: Optional[str] = None) -> Dict[str, Any]:
        """
        Fetch hosts from Tenable API using cursor-based pagination
        
        Args:
            cursor: Pagination cursor (None for first page)
            
        Returns:
            Dictionary containing hosts and pagination info:
            {
                "hosts": [...],
                "pagination": {
                    "next_cursor": "...",  # None if no more data
                    "total": 123
                }
            }
        """
        endpoint = "hosts"
        params = {}
        
        if cursor:
            params['cursor'] = cursor
            
        try:
            response = self._make_request("GET", endpoint, params=params)
            
            # Handle different response formats
            if isinstance(response, dict):
                # Standard format with pagination info
                hosts = response.get("hosts", response.get("data", []))
                pagination = response.get("pagination", {})
                
                return {
                    "hosts": hosts if isinstance(hosts, list) else [],
                    "pagination": {
                        "next_cursor": pagination.get("next_cursor"),
                        "total": pagination.get("total", len(hosts) if isinstance(hosts, list) else 0)
                    }
                }
            elif isinstance(response, list):
                # Simple list format - assume no more pages
                return {
                    "hosts": response,
                    "pagination": {
                        "next_cursor": None,
                        "total": len(response)
                    }
                }
            else:
                self.logger.warning("Tenable API: unexpected response schema")
                return {
                    "hosts": [],
                    "pagination": {"next_cursor": None, "total": 0}
                }
                
        except Exception as e:
            self.logger.error(f"Error fetching hosts: {e}")
            return {
                "hosts": [],
                "pagination": {"next_cursor": None, "total": 0}
            }
    
    def get_all_hosts(self, resume_from_last: bool = True) -> List[Dict[str, Any]]:
        """
        Fetch all hosts using cursor-based pagination with state management
        
        Args:
            resume_from_last: Whether to resume from the last known cursor position
            
        Returns:
            List of all hosts fetched
        """
        all_hosts = []
        
        # Get starting cursor position
        if resume_from_last and self.pagination_manager:
            cursor = self.pagination_manager.get_last_cursor(self.api_name)
            if cursor:
                self.logger.info(f"Resuming {self.api_name} from cursor: {cursor}")
            else:
                self.logger.info(f"Starting {self.api_name} from beginning (no previous cursor)")
        else:
            cursor = None
            self.logger.info(f"Starting {self.api_name} from beginning")
        
        total_fetched = 0
        page_count = 0
        
        while True:
            page_count += 1
            
            try:
                result = self.get_hosts(cursor=cursor)
                hosts = result["hosts"]
                pagination = result["pagination"]
                
                if not hosts:
                    self.logger.info(f"No hosts returned on page {page_count}, stopping pagination")
                    break
                
                all_hosts.extend(hosts)
                batch_size = len(hosts)
                total_fetched += batch_size
                
                self.logger.info(f"Page {page_count}: fetched {batch_size} hosts (total: {total_fetched})")
                
                # Get next cursor
                next_cursor = pagination.get("next_cursor")
                
                # Update pagination state
                if self.pagination_manager:
                    is_complete = next_cursor is None
                    self.pagination_manager.update_cursor(
                        api_name=self.api_name,
                        cursor=next_cursor,
                        total_fetched=total_fetched,
                        batch_size=batch_size,
                        is_complete=is_complete
                    )
                
                # Check if pagination is complete
                if next_cursor is None:
                    self.logger.info(f"Pagination complete for {self.api_name} (no next cursor)")
                    break
                
                cursor = next_cursor
                
                # Rate limiting
                time.sleep(0.1)
                
            except APIParameterError as e:
                self.logger.error(f"Parameter validation error: {e}")
                break
            except APIValidationError as e:
                self.logger.error(f"API validation error: {e}")
                break
            except Exception as e:
                self.logger.error(f"Unexpected error during pagination: {e}")
                break
        
        self.logger.info(f"Fetched {len(all_hosts)} total hosts from {self.api_name} in {page_count} pages")
        return all_hosts
    
    def reset_pagination_state(self) -> None:
        """Reset the pagination state for this API"""
        if self.pagination_manager:
            self.pagination_manager.reset_cursor(self.api_name)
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