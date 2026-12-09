from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.services.dashboard import summarize

NOW = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)


def add(db: Session, **kwargs) -> Ticket:
    ticket = Ticket(
        subject=kwargs.get("subject", "Ticket"),
        description=None,
        priority=kwargs.get("priority", "critical"),
        status=kwargs.get("status", "open"),
        created_at=kwargs.get("created_at", NOW),
        resolved_at=kwargs.get("resolved_at"),
        updated_at=kwargs.get("created_at", NOW),
    )
    db.add(ticket)
    db.commit()
    return ticket


def test_empty_dashboard(db_session: Session):
    summary = summarize(db_session, NOW)
    assert summary.total_tickets == 0
    assert summary.within_sla == 0
    assert summary.overdue == 0
    assert summary.resolved_late == 0
    assert summary.data_quality_exceptions == 0
    assert summary.compliance_percentage is None
    assert summary.generated_at == NOW


def test_within_sla_rolls_up_unresolved_and_resolved_on_time(db_session: Session):
    add(db_session, created_at=NOW - timedelta(hours=1))  # within_sla
    add(
        db_session,
        status="resolved",
        created_at=NOW - timedelta(hours=3),
        resolved_at=NOW - timedelta(hours=2),
    )  # resolved_on_time
    summary = summarize(db_session, NOW)
    assert summary.total_tickets == 2
    assert summary.within_sla == 2
    assert summary.compliance_percentage == 100.0


def test_overdue_and_resolved_late_and_data_quality_reconcile(db_session: Session):
    add(db_session, created_at=NOW - timedelta(hours=10))  # overdue critical
    add(
        db_session,
        status="resolved",
        created_at=NOW - timedelta(hours=10),
        resolved_at=NOW - timedelta(hours=5),
    )  # resolved_late
    add(db_session, priority=None)  # dq priority
    add(db_session, status="resolved", resolved_at=None)  # dq missing resolution
    summary = summarize(db_session, NOW)
    assert summary.total_tickets == 4
    assert summary.overdue == 1
    assert summary.resolved_late == 1
    assert summary.data_quality_exceptions == 2
    assert summary.within_sla == 0
    assert summary.compliance_percentage == 0.0
    assert (
        summary.within_sla
        + summary.overdue
        + summary.resolved_late
        + summary.data_quality_exceptions
        == summary.total_tickets
    )


def test_compliance_rounds_to_one_decimal(db_session: Session):
    add(db_session, created_at=NOW)  # within
    add(db_session, created_at=NOW)  # within
    add(db_session, created_at=NOW - timedelta(hours=10))  # overdue
    summary = summarize(db_session, NOW)
    assert summary.compliance_percentage == 66.7


def test_generated_at_normalizes_naive_clock_to_utc(db_session: Session):
    summary = summarize(db_session, NOW.replace(tzinfo=None))
    assert summary.generated_at.tzinfo is not None
    assert summary.generated_at == NOW
