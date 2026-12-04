import ipaddress
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Office router",
                    "device_type": "router",
                    "ip_address": "192.168.1.1",
                    "status": "online",
                }
            ]
        }
    )

    name: str = Field(min_length=1, max_length=100)
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus = "online"

    @field_validator("ip_address")
    @classmethod
    def validate_ipv4(cls, value: str) -> str:
        try:
            ipaddress.IPv4Address(value)
        except ValueError as error:
            raise ValueError("ip_address must be a valid IPv4 address") from error
        return value


class DeviceResponse(DeviceCreate):
    device_id: UUID


class DeviceSummaryResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class DeviceTypeAnalytics(BaseModel):
    device_type: DeviceType
    total_count: int
    online_count: int
    offline_count: int


class DeviceAlertCount(BaseModel):
    device_id: UUID
    device_name: str
    device_type: DeviceType
    status: DeviceStatus
    alert_count: int


class LatestAlertAnalytics(BaseModel):
    id: int
    device_id: UUID
    device_name: str | None
    message: str
    timestamp: datetime


class DeviceAnalyticsResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    devices_by_type: list[DeviceTypeAnalytics]
    total_alerts: int
    alerts_per_device: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    latest_alerts: list[LatestAlertAnalytics]


class StatusUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"status": "offline"}]}
    )

    status: DeviceStatus


class AlertResponse(BaseModel):
    device_id: UUID
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HealthResponse(BaseModel):
    status: Literal["ok"]
