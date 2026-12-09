from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.schemas.ticket import TicketCreate, TicketRead, TicketUpdate
from app.services.sla import evaluate, normalize_priority, normalize_utc


def to_read(ticket: Ticket, now: datetime) -> TicketRead:
    result = evaluate(
        priority=ticket.priority,
        status=ticket.status,
        created_at=ticket.created_at,
        resolved_at=ticket.resolved_at,
        now=now,
    )
    return TicketRead(
        id=ticket.id,
        subject=ticket.subject,
        description=ticket.description,
        priority=normalize_priority(ticket.priority),
        status=ticket.status,
        created_at=normalize_utc(ticket.created_at),
        resolved_at=normalize_utc(ticket.resolved_at),
        updated_at=normalize_utc(ticket.updated_at),
        sla_due_at=result.sla_due_at,
        sla_classification=result.sla_classification,
        data_quality_reason=result.data_quality_reason,
        is_overdue=result.is_overdue,
        is_resolved_late=result.is_resolved_late,
    )


def create_ticket(db: Session, payload: TicketCreate, now: datetime) -> Ticket:
    ticket = Ticket(
        subject=payload.subject.strip(),
        description=payload.description,
        priority=payload.priority.value,
        status="open",
        created_at=now,
        resolved_at=None,
        updated_at=now,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def list_tickets(db: Session, now: datetime) -> list[TicketRead]:
    tickets = db.scalars(select(Ticket).order_by(Ticket.created_at.desc(), Ticket.id.desc())).all()
    return [to_read(ticket, now) for ticket in tickets]


def get_ticket(db: Session, ticket_id: int) -> Ticket | None:
    return db.get(Ticket, ticket_id)


def update_ticket(db: Session, ticket: Ticket, payload: TicketUpdate, now: datetime) -> Ticket:
    data = payload.model_dump(exclude_unset=True)

    if "subject" in data and data["subject"] is not None:
        ticket.subject = data["subject"].strip()
    if "description" in data:
        ticket.description = data["description"]
    if "priority" in data and data["priority"] is not None:
        ticket.priority = data["priority"].value

    if "status" in data and data["status"] is not None:
        new_status = data["status"].value
        if new_status == "resolved":
            if ticket.status != "resolved":
                ticket.resolved_at = now
        else:
            ticket.resolved_at = None
        ticket.status = new_status

    ticket.updated_at = now
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket
