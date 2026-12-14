from datetime import UTC, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(UTC)


class DeviceType(str, Enum):
    ROUTER = "router"
    SWITCH = "switch"
    FIREWALL = "firewall"
    SERVER = "server"


class DeviceStatus(str, Enum):
    ONLINE = "online"
    DEGRADED = "degraded"
    OFFLINE = "offline"


class EventSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Interface(BaseModel):
    id: str
    name: str
    name_ar: str | None = None
    status: Literal["up", "down"] = "up"
    speed_mbps: int = 1000


class Device(BaseModel):
    id: str
    name: str
    name_ar: str | None = None
    type: DeviceType
    role: str
    role_ar: str | None = None
    site: str
    site_ar: str | None = None
    status: DeviceStatus = DeviceStatus.ONLINE
    cpu_percent: float = Field(ge=0, le=100)
    memory_percent: float = Field(ge=0, le=100)
    interfaces: list[Interface]


class Link(BaseModel):
    id: str
    source: str
    target: str
    source_interface: str
    target_interface: str
    status: Literal["up", "down"] = "up"
    latency_ms: float = 2.0
    packet_loss_percent: float = 0.0


class LabEvent(BaseModel):
    id: str
    timestamp: datetime = Field(default_factory=utc_now)
    severity: EventSeverity
    category: str
    message: str
    message_ar: str | None = None
    device_id: str | None = None


class Incident(BaseModel):
    id: str
    title: str
    title_ar: str | None = None
    description: str
    description_ar: str | None = None
    severity: EventSeverity
    status: Literal["open", "acknowledged", "resolved"] = "open"
    created_at: datetime = Field(default_factory=utc_now)
    device_id: str | None = None


class FaultRequest(BaseModel):
    target_id: str = Field(min_length=1)
    fault_type: Literal["device_down", "interface_down", "packet_loss", "high_latency"]
    interface_id: str | None = None
    value: float | None = Field(default=None, ge=0)


class Fault(BaseModel):
    id: str
    target_id: str
    fault_type: str
    interface_id: str | None = None
    value: float | None = None
    active: bool = True
    created_at: datetime = Field(default_factory=utc_now)


class LabCommandRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    command: str = Field(min_length=1, max_length=160)
