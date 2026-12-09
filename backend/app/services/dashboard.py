from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.schemas.dashboard import DashboardSummary
from app.schemas.ticket import SlaClassification
from app.services.sla import evaluate, normalize_utc


def summarize(db: Session, now: datetime) -> DashboardSummary:
    now = normalize_utc(now)
    assert now is not None
    tickets = db.scalars(select(Ticket)).all()

    counts = {
        SlaClassification.within_sla: 0,
        SlaClassification.overdue: 0,
        SlaClassification.resolved_on_time: 0,
        SlaClassification.resolved_late: 0,
        SlaClassification.data_quality_exception: 0,
    }
    for ticket in tickets:
        result = evaluate(
            priority=ticket.priority,
            status=ticket.status,
            created_at=ticket.created_at,
            resolved_at=ticket.resolved_at,
            now=now,
        )
        counts[result.sla_classification] += 1

    total = len(tickets)
    within = counts[SlaClassification.within_sla] + counts[SlaClassification.resolved_on_time]
    compliance = round(within / total * 100, 1) if total else None

    return DashboardSummary(
        total_tickets=total,
        within_sla=within,
        overdue=counts[SlaClassification.overdue],
        resolved_late=counts[SlaClassification.resolved_late],
        data_quality_exceptions=counts[SlaClassification.data_quality_exception],
        compliance_percentage=compliance,
        generated_at=now,
    )
