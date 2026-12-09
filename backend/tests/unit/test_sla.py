from datetime import datetime, timedelta, timezone

import pytest

from app.schemas.ticket import DataQualityReason, SlaClassification
from app.services.sla import SLA_HOURS, due_at, evaluate, normalize_utc

CREATED = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)


def run(priority="critical", status="open", now=None, resolved_at=None, created_at=CREATED):
    return evaluate(
        priority=priority,
        status=status,
        created_at=created_at,
        resolved_at=resolved_at,
        now=now or CREATED,
    )


def test_priority_windows():
    assert SLA_HOURS == {"critical": 4, "high": 8, "medium": 24, "low": 48}


@pytest.mark.parametrize(
    ("priority", "hours"),
    [("critical", 4), ("high", 8), ("medium", 24), ("low", 48)],
)
def test_due_at_matches_priority_window(priority, hours):
    assert due_at(CREATED, priority) == CREATED + timedelta(hours=hours)


def test_weekend_counts_as_elapsed_calendar_time():
    friday = datetime(2026, 1, 2, 17, 0, tzinfo=timezone.utc)
    assert due_at(friday, "high") == datetime(2026, 1, 3, 1, 0, tzinfo=timezone.utc)


def test_naive_datetime_is_normalized_to_utc():
    naive = datetime(2026, 1, 5, 9, 0)
    assert normalize_utc(naive) == CREATED


def test_unresolved_before_due_is_within_sla():
    result = run(now=CREATED + timedelta(hours=3, minutes=59))
    assert result.sla_classification is SlaClassification.within_sla
    assert result.is_overdue is False
    assert result.is_resolved_late is False


def test_unresolved_exactly_at_due_is_within_sla():
    result = run(now=CREATED + timedelta(hours=4))
    assert result.sla_classification is SlaClassification.within_sla
    assert result.is_overdue is False


def test_unresolved_after_due_is_overdue():
    result = run(now=CREATED + timedelta(hours=4, seconds=1))
    assert result.sla_classification is SlaClassification.overdue
    assert result.is_overdue is True
    assert result.is_resolved_late is False


def test_resolved_before_due_is_resolved_on_time():
    result = run(status="resolved", resolved_at=CREATED + timedelta(hours=1), now=CREATED + timedelta(hours=2))
    assert result.sla_classification is SlaClassification.resolved_on_time
    assert result.is_overdue is False
    assert result.is_resolved_late is False


def test_resolved_exactly_at_due_is_resolved_on_time():
    result = run(status="resolved", resolved_at=CREATED + timedelta(hours=4), now=CREATED + timedelta(hours=10))
    assert result.sla_classification is SlaClassification.resolved_on_time
    assert result.is_resolved_late is False


def test_resolved_after_due_is_resolved_late():
    result = run(status="resolved", resolved_at=CREATED + timedelta(hours=5), now=CREATED + timedelta(hours=10))
    assert result.sla_classification is SlaClassification.resolved_late
    assert result.is_overdue is False
    assert result.is_resolved_late is True


def test_resolved_without_timestamp_is_data_quality_exception():
    result = run(status="resolved", resolved_at=None, now=CREATED + timedelta(hours=100))
    assert result.sla_classification is SlaClassification.data_quality_exception
    assert result.data_quality_reason is DataQualityReason.missing_resolution_timestamp
    assert result.sla_due_at == CREATED + timedelta(hours=4)
    assert result.is_overdue is False
    assert result.is_resolved_late is False


def test_missing_priority_is_data_quality_exception_without_due():
    result = run(priority=None, now=CREATED)
    assert result.sla_classification is SlaClassification.data_quality_exception
    assert result.data_quality_reason is DataQualityReason.missing_or_invalid_priority
    assert result.sla_due_at is None
    assert result.is_overdue is False
    assert result.is_resolved_late is False


def test_unrecognized_priority_is_data_quality_exception_without_due():
    result = run(priority="urgent", now=CREATED)
    assert result.sla_classification is SlaClassification.data_quality_exception
    assert result.data_quality_reason is DataQualityReason.missing_or_invalid_priority
    assert result.sla_due_at is None


def test_invalid_priority_takes_precedence_over_missing_resolution():
    result = run(priority="urgent", status="resolved", resolved_at=None)
    assert result.sla_classification is SlaClassification.data_quality_exception
    assert result.data_quality_reason is DataQualityReason.missing_or_invalid_priority


def test_priority_change_recalculates_due_from_original_creation():
    medium_due = due_at(CREATED, "medium")
    critical_due = due_at(CREATED, "critical")
    assert medium_due == CREATED + timedelta(hours=24)
    assert critical_due == CREATED + timedelta(hours=4)
    assert critical_due - CREATED == timedelta(hours=4)


def test_non_priority_state_changes_do_not_shift_due():
    before = run(now=CREATED + timedelta(hours=1))
    after = run(status="in_progress", now=CREATED + timedelta(hours=5))
    assert before.sla_due_at == after.sla_due_at == CREATED + timedelta(hours=4)
    assert after.sla_classification is SlaClassification.overdue


def test_reopened_ticket_retains_original_due_and_is_re_evaluated():
    resolved = run(status="resolved", resolved_at=CREATED + timedelta(hours=1))
    reopened = run(status="in_progress", now=CREATED + timedelta(hours=5))
    assert resolved.sla_due_at == reopened.sla_due_at
    assert resolved.sla_classification is SlaClassification.resolved_on_time
    assert reopened.sla_classification is SlaClassification.overdue
    assert reopened.is_overdue is True
