from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Priority(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class Status(str, Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"


class SlaClassification(str, Enum):
    within_sla = "within_sla"
    overdue = "overdue"
    resolved_on_time = "resolved_on_time"
    resolved_late = "resolved_late"
    data_quality_exception = "data_quality_exception"


class DataQualityReason(str, Enum):
    missing_or_invalid_priority = "missing_or_invalid_priority"
    missing_resolution_timestamp = "missing_resolution_timestamp"


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    priority: Priority

    @field_validator("subject", mode="before")
    @classmethod
    def _trim_subject(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    priority: Priority | None = None
    status: Status | None = None

    @field_validator("subject", mode="before")
    @classmethod
    def _trim_subject(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def _validate_patch(self) -> "TicketUpdate":
        supplied = self.model_fields_set
        if not supplied:
            raise ValueError("At least one editable field must be supplied")
        for field_name in ("subject", "priority", "status"):
            if field_name in supplied and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} must not be null")
        return self


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject: str
    description: str | None
    priority: Priority | None
    status: Status
    created_at: datetime
    resolved_at: datetime | None
    updated_at: datetime
    sla_due_at: datetime | None
    sla_classification: SlaClassification
    data_quality_reason: DataQualityReason | None
    is_overdue: bool
    is_resolved_late: bool


class Health(BaseModel):
    status: Literal["ok"] = "ok"
