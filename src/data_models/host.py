"""
Host data models for unified schema across different vendors
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional, List, Any, TypedDict, Literal
from pydantic import BaseModel, Field


class Host(BaseModel):
    """Base host model for vendor-specific data"""
    id: str
    hostname: str
    ip_address: str
    vendor: str
    raw_data: Dict[str, Any]


class UnifiedHost(BaseModel):
    """Unified host schema for normalized data across vendors"""
    id: str = Field(..., description="Unique identifier")
    hostname: str = Field(..., description="Host hostname")
    ip_address: str = Field(..., description="Primary IP address")
    mac_address: Optional[str] = Field(None, description="MAC address")
    os_name: str = Field(..., description="Operating system name")
    os_version: str = Field(..., description="Operating system version")
    first_seen: datetime = Field(..., description="First seen timestamp")
    last_seen: datetime = Field(..., description="Last seen timestamp")
    vendor: str = Field(..., description="Source vendor (qualys/crowdstrike/tenable)")
    external_ip: Optional[str] = Field(None, description="External IP address")
    cloud_provider: Optional[str] = Field(None, description="Cloud provider")
    instance_id: Optional[str] = Field(None, description="Cloud instance ID")
    raw_data: Dict[str, Any] = Field(..., description="Original vendor data")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


@dataclass
class DeduplicationResult:
    """Result of host deduplication process"""
    primary_host: UnifiedHost
    duplicate_hosts: List[UnifiedHost]
    confidence_score: float
    merge_reason: str 


# ---------------------------------------------------------------------------
# Typed representations for raw (vendor-specific) host dictionaries
# ---------------------------------------------------------------------------


class RawHostDict(TypedDict, total=False):
    """Lightweight typing for the un-normalised host dictionaries used
    throughout the synthetic-data generators and mock API responses.

    Only the most common keys are declared; *total=False* allows extra
    vendor-specific fields to pass type-checking without stubs.
    """

    _id: str
    ip_address: str
    hostname: str
    os_name: str
    os_version: str
    cloud_provider: str
    vendor: Literal["qualys", "crowdstrike", "tenable"]
    first_seen: datetime
    last_seen: datetime
    status: str
    location: str
    department: str
    criticality: str
    mac_address: str
    external_ip: str
    instance_id: str 