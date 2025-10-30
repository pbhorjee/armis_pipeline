"""
Tests for API constraints and error handling

Note: These constraints apply to Qualys and CrowdStrike APIs which use skip/limit pagination.
Tenable API uses cursor-based pagination and doesn't have these constraints.
"""

import pytest
from unittest.mock import Mock, patch
from src.api_clients.errors import (
    APIParameterError, 
    APIValidationError, 
    validate_api_parameters,
    parse_api_error_response
)
from src.api_clients import QualysClient, CrowdStrikeClient, TenableClient


class TestAPIParameterValidation:
    """Test API parameter validation"""
    
    def test_valid_parameters(self):
        """Test that valid parameters pass validation"""
        # Should not raise any exceptions
        validate_api_parameters(skip=0, limit=1)
        validate_api_parameters(skip=0, limit=2)
        validate_api_parameters(skip=6, limit=1)  # 6+1=7, valid
        validate_api_parameters(skip=5, limit=2)  # 5+2=7, valid
    
    def test_invalid_limit_too_small(self):
        """Test that limit=0 raises error"""
        with pytest.raises(APIParameterError) as exc_info:
            validate_api_parameters(skip=0, limit=0)
        assert "Limit must be greater than 0" in str(exc_info.value)
        assert exc_info.value.parameter == "limit"
        assert exc_info.value.value == 0
    
    def test_invalid_limit_too_large(self):
        """Test that limit=3 raises error"""
        with pytest.raises(APIParameterError) as exc_info:
            validate_api_parameters(skip=0, limit=3)
        assert "Limit must be less than or equal to 2" in str(exc_info.value)
        assert exc_info.value.parameter == "limit"
        assert exc_info.value.value == 3
    
    def test_invalid_skip_too_small(self):
        """Test that skip=-1 raises error"""
        with pytest.raises(APIParameterError) as exc_info:
            validate_api_parameters(skip=-1, limit=1)
        assert "Skip must be greater than or equal to 0" in str(exc_info.value)
        assert exc_info.value.parameter == "skip"
        assert exc_info.value.value == -1
    
    def test_invalid_skip_too_large(self):
        """Test that skip=8 raises error"""
        with pytest.raises(APIParameterError) as exc_info:
            validate_api_parameters(skip=8, limit=1)
        assert "Skip must be less than or equal to 7" in str(exc_info.value)
        assert exc_info.value.parameter == "skip"
        assert exc_info.value.value == 8
    
    def test_invalid_skip_plus_limit(self):
        """Test that skip+limit > 7 raises error"""
        with pytest.raises(APIParameterError) as exc_info:
            validate_api_parameters(skip=6, limit=2)
        assert "Skip + limit combination exceeds maximum records (7)" in str(exc_info.value)
        assert exc_info.value.parameter == "skip(6) + limit(2)"
        assert exc_info.value.value == 8


class TestErrorResponseParsing:
    """Test parsing of API error responses"""
    
    def test_parse_valid_error_response(self):
        """Test parsing a valid error response"""
        error_response = {
            "error": [
                {
                    "code": "too_small",
                    "minimum": 1,
                    "type": "number",
                    "inclusive": True,
                    "exact": False,
                    "message": "Number must be greater than or equal to 1",
                    "path": []
                }
            ]
        }
        
        errors = parse_api_error_response(error_response)
        assert len(errors) == 1
        assert errors[0].code == "too_small"
        assert errors[0].message == "Number must be greater than or equal to 1"
        assert errors[0].minimum == 1
        assert errors[0].maximum is None
    
    def test_parse_error_response_with_maximum(self):
        """Test parsing error response with maximum value"""
        error_response = {
            "error": [
                {
                    "code": "too_big",
                    "maximum": 2,
                    "type": "number",
                    "inclusive": True,
                    "exact": False,
                    "message": "Number must be less than or equal to 2",
                    "path": []
                }
            ]
        }
        
        errors = parse_api_error_response(error_response)
        assert len(errors) == 1
        assert errors[0].code == "too_big"
        assert errors[0].message == "Number must be less than or equal to 2"
        assert errors[0].maximum == 2
        assert errors[0].minimum is None
    
    def test_parse_empty_error_response(self):
        """Test parsing response with no error field"""
        response = {"data": "some data"}
        errors = parse_api_error_response(response)
        assert len(errors) == 0
    
    def test_parse_malformed_error_response(self):
        """Test parsing malformed error response"""
        response = {"error": "not a list"}
        errors = parse_api_error_response(response)
        assert len(errors) == 0


class TestAPIClientConstraints:
    """Test API client constraint handling"""
    
    @patch('src.api_clients.base_client.requests.Session')
    def test_qualys_client_parameter_validation(self, mock_session):
        """Test that QualysClient validates parameters before making requests"""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = []
        mock_session.return_value.request.return_value = mock_response
        
        client = QualysClient(
            base_url="http://localhost:8001",
            token="mock_token"
        )
        
        # Test valid parameters
        try:
            hosts = client.get_hosts_with_validation(skip=0, limit=1)
            assert isinstance(hosts, list)
        except Exception as e:
            pytest.fail(f"Valid parameters should not raise exception: {e}")
        
        # Test invalid parameters
        with pytest.raises(APIParameterError):
            client.get_hosts_with_validation(skip=0, limit=0)
        
        with pytest.raises(APIParameterError):
            client.get_hosts_with_validation(skip=0, limit=3)
    
    @patch('src.api_clients.base_client.requests.Session')
    def test_crowdstrike_client_parameter_validation(self, mock_session):
        """Test that CrowdStrikeClient validates parameters before making requests"""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = []
        mock_session.return_value.request.return_value = mock_response
        
        client = CrowdStrikeClient(
            base_url="http://localhost:8002",
            token="mock_token"
        )
        
        # Test valid parameters
        try:
            hosts = client.get_hosts_with_validation(skip=0, limit=2)
            assert isinstance(hosts, list)
        except Exception as e:
            pytest.fail(f"Valid parameters should not raise exception: {e}")
        
        # Test invalid parameters
        with pytest.raises(APIParameterError):
            client.get_hosts_with_validation(skip=8, limit=1)
        
        with pytest.raises(APIParameterError):
            client.get_hosts_with_validation(skip=6, limit=2)


class TestErrorHandling:
    """Test error handling in API clients"""
    
    def test_api_validation_error_str(self):
        """Test string representation of APIValidationError"""
        errors = [
            Mock(code="too_small", message="Number must be greater than or equal to 1"),
            Mock(code="too_big", message="Number must be less than or equal to 2")
        ]
        
        error = APIValidationError("Test error", errors, 500)
        error_str = str(error)
        
        assert "API Validation Error (500)" in error_str
        assert "too_small: Number must be greater than or equal to 1" in error_str
        assert "too_big: Number must be less than or equal to 2" in error_str
    
    def test_api_parameter_error_str(self):
        """Test string representation of APIParameterError"""
        error = APIParameterError(
            "Limit must be greater than 0",
            "limit",
            0,
            "must be 1 or 2"
        )
        
        error_str = str(error)
        assert "Limit must be greater than 0" in error_str


if __name__ == "__main__":
    pytest.main([__file__]) 