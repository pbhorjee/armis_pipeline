"""
Host data models for unified schema across different vendors
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional, List, Any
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
    vendor: str = Field(..., description="Source vendor (qualys/crowdstrike)")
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