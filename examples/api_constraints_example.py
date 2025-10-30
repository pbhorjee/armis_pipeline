#!/usr/bin/env python3
"""
Example demonstrating API constraints and error handling
"""

import logging
import sys
import os
from typing import List, Dict, Any

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.api_clients import QualysClient, CrowdStrikeClient, TenableClient
from src.api_clients.errors import APIValidationError, APIParameterError

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def demonstrate_api_constraints():
    """Demonstrate how to properly use the API with constraints
    
    Note: This example focuses on Qualys and CrowdStrike APIs which use skip/limit pagination.
    Tenable API uses cursor-based pagination and doesn't have these skip/limit constraints.
    """
    
    # Configuration (adjust URLs if your mock servers run on different ports)
    config = {
        "qualys": {
            "base_url": "http://localhost:8001",
            "token": "mock_token",
            "timeout": 30,
            "retry_attempts": 3
        },
        "crowdstrike": {
            "base_url": "http://localhost:8002",
            "token": "mock_token", 
            "timeout": 30,
            "retry_attempts": 3
        }
    }
    
    print("=== API Constraints Example ===\n")
    
    # Initialize clients
    qualys_client = QualysClient(**config["qualys"])
    crowdstrike_client = CrowdStrikeClient(**config["crowdstrike"])
    
    # Example 1: Proper pagination with constraints
    print("Example 1: Proper pagination with constraints")
    print("Fetching all hosts from Qualys using constrained batch sizes...")
    
    try:
        all_hosts = qualys_client.get_all_hosts(batch_size=2, resume_from_last=False)
        print(f"✓ Successfully fetched {len(all_hosts)} hosts from Qualys")
        
        # Show pagination stats
        stats = qualys_client.get_pagination_stats()
        print(f"Pagination stats: {stats}")
        
    except Exception as e:
        print(f"✗ Error fetching hosts: {e}")
    
    # Example 2: Manual pagination with validation
    print("\nExample 2: Manual pagination with validation")
    
    for skip in range(0, 8, 2):  # Skip 0, 2, 4, 6
        try:
            hosts = qualys_client.get_hosts_with_validation(skip=skip, limit=2)
            print(f"✓ Skip {skip}, Limit 2: Retrieved {len(hosts)} hosts")
        except APIParameterError as e:
            print(f"✗ Parameter error at skip {skip}: {e}")
        except APIValidationError as e:
            print(f"✗ API validation error at skip {skip}: {e}")
        except Exception as e:
            print(f"✗ Unexpected error at skip {skip}: {e}")
    
    # Example 3: Error handling for invalid parameters
    print("\nExample 3: Error handling for invalid parameters")
    
    invalid_tests = [
        {"skip": 0, "limit": 0, "description": "Limit too small"},
        {"skip": 0, "limit": 3, "description": "Limit too large"},
        {"skip": 8, "limit": 1, "description": "Skip too large"},
        {"skip": 6, "limit": 2, "description": "Skip + limit exceeds 7"}
    ]
    
    for test in invalid_tests:
        try:
            hosts = qualys_client.get_hosts_with_validation(
                skip=test["skip"], 
                limit=test["limit"]
            )
            print(f"✓ {test['description']}: Retrieved {len(hosts)} hosts")
        except APIParameterError as e:
            print(f"✓ {test['description']}: Correctly caught parameter error - {e}")
        except APIValidationError as e:
            print(f"✓ {test['description']}: Correctly caught API validation error - {e}")
        except Exception as e:
            print(f"✗ {test['description']}: Unexpected error - {e}")
    
    # Example 4: Comparing both APIs
    print("\nExample 4: Comparing both APIs")
    
    for api_name, client in [("Qualys", qualys_client), ("CrowdStrike", crowdstrike_client)]:
        try:
            hosts = client.get_hosts_with_validation(skip=0, limit=2)
            print(f"✓ {api_name}: Retrieved {len(hosts)} hosts")
        except Exception as e:
            print(f"✗ {api_name}: Error - {e}")
    
    print("\n=== Example completed ===")

def demonstrate_error_recovery():
    """Demonstrate error recovery strategies"""
    
    print("\n=== Error Recovery Strategies ===\n")
    
    config = {
        "base_url": "http://localhost:8001",
        "token": "mock_token",
        "timeout": 30,
        "retry_attempts": 3
    }
    
    client = QualysClient(**config)
    
    # Strategy 1: Try different batch sizes
    print("Strategy 1: Try different batch sizes")
    batch_sizes = [3, 2, 1]  # Start with invalid, fall back to valid
    
    for batch_size in batch_sizes:
        try:
            hosts = client.get_all_hosts(batch_size=batch_size, resume_from_last=False)
            print(f"✓ Success with batch size {batch_size}: {len(hosts)} hosts")
            break
        except APIParameterError as e:
            print(f"✗ Batch size {batch_size} failed: {e}")
        except Exception as e:
            print(f"✗ Unexpected error with batch size {batch_size}: {e}")
    
    # Strategy 2: Manual pagination with error handling
    print("\nStrategy 2: Manual pagination with error handling")
    
    all_hosts = []
    skip = 0
    
    while skip < 8:  # Maximum skip value
        try:
            hosts = client.get_hosts_with_validation(skip=skip, limit=2)
            if not hosts:
                break
            all_hosts.extend(hosts)
            skip += len(hosts)
            print(f"✓ Retrieved {len(hosts)} hosts at skip {skip-len(hosts)}, total: {len(all_hosts)}")
        except APIParameterError as e:
            print(f"✗ Parameter error at skip {skip}: {e}")
            break
        except APIValidationError as e:
            print(f"✗ API validation error at skip {skip}: {e}")
            break
        except Exception as e:
            print(f"✗ Unexpected error at skip {skip}: {e}")
            break
    
    print(f"Total hosts collected: {len(all_hosts)}")
    
    print("\n=== Error recovery completed ===")

if __name__ == "__main__":
    demonstrate_api_constraints()
    demonstrate_error_recovery() 