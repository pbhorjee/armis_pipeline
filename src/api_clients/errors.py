"""
API client error handling and custom exceptions
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass


@dataclass
class APIErrorDetail:
    """Represents a single error detail from API response"""
    code: str
    message: str
    field_path: Optional[str] = None
    minimum: Optional[int] = None
    maximum: Optional[int] = None


class APIValidationError(Exception):
    """Raised when API returns validation errors (400/500 with error details)"""
    
    def __init__(self, message: str, errors: List[APIErrorDetail], status_code: int = 500):
        self.message = message
        self.errors = errors
        self.status_code = status_code
        super().__init__(self.message)
    
    def __str__(self) -> str:
        error_details = "\n".join([f"- {error.code}: {error.message}" for error in self.errors])
        return f"API Validation Error ({self.status_code}): {self.message}\n{error_details}"


class APIParameterError(Exception):
    """Raised when API parameters are invalid before making request"""
    
    def __init__(self, message: str, parameter: str, value: Any, constraint: str):
        self.message = message
        self.parameter = parameter
        self.value = value
        self.constraint = constraint
        super().__init__(self.message)


def parse_api_error_response(response_data: Dict[str, Any]) -> List[APIErrorDetail]:
    """
    Parse error response from mock APIs
    
    Expected format:
    {
        "error": [
            {
                "code": "too_small",
                "minimum": 1,
                "type": "number",
                "inclusive": true,
                "exact": false,
                "message": "Number must be greater than or equal to 1",
                "path": []
            }
        ]
    }
    """
    errors = []
    
    if "error" in response_data:
        error_list = response_data["error"]
        if isinstance(error_list, list):
            for error in error_list:
                if isinstance(error, dict):
                    error_detail = APIErrorDetail(
                        code=error.get("code", "unknown"),
                        message=error.get("message", "Unknown error"),
                        field_path=error.get("path", []),
                        minimum=error.get("minimum"),
                        maximum=error.get("maximum")
                    )
                    errors.append(error_detail)
    
    return errors


def validate_api_parameters(skip: int, limit: int) -> None:
    """
    Validate API parameters according to mock server constraints
    
    Raises:
        APIParameterError: If parameters don't meet constraints
    """
    # Validate limit (must be 1 or 2)
    if limit <= 0:
        raise APIParameterError(
            "Limit must be greater than 0",
            "limit",
            limit,
            "must be 1 or 2"
        )
    
    if limit > 2:
        raise APIParameterError(
            "Limit must be less than or equal to 2",
            "limit", 
            limit,
            "must be 1 or 2"
        )
    
    # Validate skip (must be 0-7)
    if skip < 0:
        raise APIParameterError(
            "Skip must be greater than or equal to 0",
            "skip",
            skip,
            "must be between 0 and 7"
        )
    
    if skip > 7:
        raise APIParameterError(
            "Skip must be less than or equal to 7",
            "skip",
            skip,
            "must be between 0 and 7"
        )
    
    # Validate skip + limit doesn't exceed 7
    if skip + limit > 7:
        raise APIParameterError(
            "Skip + limit combination exceeds maximum records (7)",
            f"skip({skip}) + limit({limit})",
            skip + limit,
            "must not exceed 7"
        ) 