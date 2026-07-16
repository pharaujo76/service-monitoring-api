from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    base_url: str | None = None


class ServiceOut(BaseModel):
    id: int
    name: str
    base_url: str | None
    created_at: datetime


class ServiceStatus(str, Enum):
    healthy = "healthy"
    degraded = "degraded"
    down = "down"


class HeartbeatIn(BaseModel):
    status: ServiceStatus
    latency_ms: float | None = Field(default=None, ge=0)


class HeartbeatOut(BaseModel):
    id: int
    service_id: int
    status: ServiceStatus
    latency_ms: float | None
    checked_at: datetime


class UptimeOut(BaseModel):
    service_id: int
    window_minutes: int
    total_checks: int
    healthy_checks: int
    uptime_percent: float


class IncidentOut(BaseModel):
    service_id: int
    name: str
    last_status: ServiceStatus
    last_checked_at: datetime
