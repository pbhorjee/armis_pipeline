#!/usr/bin/env python3
"""
Test script to verify pagination state management functionality
"""

import sys
import os
import time
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.storage.pagination_state import PaginationStateManager
from src.api_clients.qualys_client import QualysClient
from src.api_clients.crowdstrike_client import CrowdStrikeClient


def test_pagination_state_manager():
    """Test the pagination state manager functionality"""
    print("🧪 Testing Pagination State Manager")
    print("=" * 50)
    
    try:
        # Initialize pagination state manager
        pagination_manager = PaginationStateManager()
        print("✅ Pagination state manager initialized")
        
        # Test initial state
        initial_skip = pagination_manager.get_last_skip("test_api")
        assert initial_skip == 0, f"Expected initial skip=0, got {initial_skip}"
        print("✅ Initial skip state correct")
        
        # Test updating skip (constrained to 0-7 for mock APIs)
        pagination_manager.update_skip("test_api", 5, 5, 2)
        updated_skip = pagination_manager.get_last_skip("test_api")
        assert updated_skip == 5, f"Expected skip=5, got {updated_skip}"
        print("✅ Skip update working")
        
        # Test multiple APIs (constrained to 0-7 for mock APIs)
        pagination_manager.update_skip("qualys", 6, 6, 2)
        pagination_manager.update_skip("crowdstrike", 4, 4, 2)
        
        qualys_skip = pagination_manager.get_last_skip("qualys")
        crowdstrike_skip = pagination_manager.get_last_skip("crowdstrike")
        
        assert qualys_skip == 6, f"Expected Qualys skip=6, got {qualys_skip}"
        assert crowdstrike_skip == 4, f"Expected CrowdStrike skip=4, got {crowdstrike_skip}"
        print("✅ Multiple API state management working")
        
        # Test statistics
        stats = pagination_manager.get_pagination_stats()
        assert stats["total_apis"] >= 3, f"Expected at least 3 APIs, got {stats['total_apis']}"
        print("✅ Statistics retrieval working")
        
        # Test reset functionality
        pagination_manager.reset_skip("test_api")
        reset_skip = pagination_manager.get_last_skip("test_api")
        assert reset_skip == 0, f"Expected reset skip=0, got {reset_skip}"
        print("✅ Reset functionality working")
        
        pagination_manager.close()
        print("✅ Pagination state manager test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Pagination state manager test failed: {e}")
        return False


def test_api_client_integration():
    """Test API client integration with pagination state"""
    print("\n🧪 Testing API Client Integration")
    print("=" * 50)
    
    try:
        # Test Qualys client
        qualys_client = QualysClient(
            base_url="http://localhost:8000",
            token="test_token",
            enable_pagination_state=True
        )
        print("✅ Qualys client initialized with pagination state")
        
        # Test CrowdStrike client
        crowdstrike_client = CrowdStrikeClient(
            base_url="http://localhost:8000",
            token="test_token",
            enable_pagination_state=True
        )
        print("✅ CrowdStrike client initialized with pagination state")
        
        # Test pagination stats
        qualys_stats = qualys_client.get_pagination_stats()
        crowdstrike_stats = crowdstrike_client.get_pagination_stats()
        
        print(f"✅ Qualys pagination stats: {qualys_stats}")
        print(f"✅ CrowdStrike pagination stats: {crowdstrike_stats}")
        
        # Test reset functionality
        qualys_client.reset_pagination_state()
        crowdstrike_client.reset_pagination_state()
        print("✅ Reset functionality working on API clients")
        
        # Close clients
        qualys_client.close()
        crowdstrike_client.close()
        print("✅ API client integration test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ API client integration test failed: {e}")
        return False


def test_resume_functionality():
    """Test resume functionality simulation"""
    print("\n🧪 Testing Resume Functionality")
    print("=" * 50)
    
    try:
        pagination_manager = PaginationStateManager()
        
        # Simulate interrupted API call (constrained to 0-7 for mock APIs)
        print("Simulating interrupted API call...")
        pagination_manager.update_skip("test_resume", 5, 5, 2)
        
        # Simulate system restart and resume
        print("Simulating system restart...")
        time.sleep(1)  # Simulate restart delay
        
        # Resume from last known position
        last_skip = pagination_manager.get_last_skip("test_resume")
        print(f"Resuming from skip={last_skip}")
        
        # Continue processing (constrained to 0-7 for mock APIs)
        pagination_manager.update_skip("test_resume", 7, 7, 2)
        final_skip = pagination_manager.get_last_skip("test_resume")
        
        assert final_skip == 7, f"Expected final skip=7, got {final_skip}"
        print("✅ Resume functionality working correctly")
        
        pagination_manager.close()
        return True
        
    except Exception as e:
        print(f"❌ Resume functionality test failed: {e}")
        return False


def main():
    """Run all pagination state tests"""
    print("🚀 Pagination State Management Test Suite")
    print("=" * 60)
    
    tests = [
        ("Pagination State Manager", test_pagination_state_manager),
        ("API Client Integration", test_api_client_integration),
        ("Resume Functionality", test_resume_functionality)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 Running {test_name} test...")
        if test_func():
            passed += 1
            print(f"✅ {test_name} test PASSED")
        else:
            print(f"❌ {test_name} test FAILED")
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All pagination state tests passed!")
        print("\n💡 You can now run the pagination state demo:")
        print("   python examples/pagination_state_demo.py")
    else:
        print("⚠️  Some tests failed. Check MongoDB connection and try again.")
        print("\n💡 Make sure MongoDB is running:")
        print("   docker run -d -p 27017:27017 --name mongodb mongo:latest")


if __name__ == "__main__":
    main() 