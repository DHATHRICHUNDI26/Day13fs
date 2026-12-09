from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.schemas.ticket import DataQualityReason, Priority, SlaClassification, Status

SLA_HOURS: dict[str, int] = {
    Priority.critical.value: 4,
    Priority.high.value: 8,
    Priority.medium.value: 24,
    Priority.low.value: 48,
}


def normalize_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def normalize_priority(priority: str | None) -> str | None:
    if priority is None:
        return None
    value = priority.strip().lower()
    return value if value in SLA_HOURS else None


def due_at(created_at: datetime, priority: str | None) -> datetime | None:
    normalized_priority = normalize_priority(priority)
    if normalized_priority is None:
        return None
    created = normalize_utc(created_at)
    assert created is not None
    return created + timedelta(hours=SLA_HOURS[normalized_priority])


@dataclass(frozen=True)
class SlaResult:
    sla_due_at: datetime | None
    sla_classification: SlaClassification
    data_quality_reason: DataQualityReason | None
    is_overdue: bool
    is_resolved_late: bool


def evaluate(
    *,
    priority: str | None,
    status: str,
    created_at: datetime,
    resolved_at: datetime | None,
    now: datetime,
) -> SlaResult:
    """Canonical SLA evaluator used by both ticket responses and the dashboard."""
    now = normalize_utc(now)
    assert now is not None
    normalized_priority = normalize_priority(priority)

    if normalized_priority is None:
        return SlaResult(
            sla_due_at=None,
            sla_classification=SlaClassification.data_quality_exception,
            data_quality_reason=DataQualityReason.missing_or_invalid_priority,
            is_overdue=False,
            is_resolved_late=False,
        )

    due = due_at(created_at, normalized_priority)
    assert due is not None
    resolved = normalize_utc(resolved_at)

    if status == Status.resolved.value:
        if resolved is None:
            return SlaResult(
                sla_due_at=due,
                sla_classification=SlaClassification.data_quality_exception,
                data_quality_reason=DataQualityReason.missing_resolution_timestamp,
                is_overdue=False,
                is_resolved_late=False,
            )
        if resolved <= due:
            return SlaResult(
                sla_due_at=due,
                sla_classification=SlaClassification.resolved_on_time,
                data_quality_reason=None,
                is_overdue=False,
                is_resolved_late=False,
            )
        return SlaResult(
            sla_due_at=due,
            sla_classification=SlaClassification.resolved_late,
            data_quality_reason=None,
            is_overdue=False,
            is_resolved_late=True,
        )

    if now <= due:
        return SlaResult(
            sla_due_at=due,
            sla_classification=SlaClassification.within_sla,
            data_quality_reason=None,
            is_overdue=False,
            is_resolved_late=False,
        )
    return SlaResult(
        sla_due_at=due,
        sla_classification=SlaClassification.overdue,
        data_quality_reason=None,
        is_overdue=True,
        is_resolved_late=False,
    )
