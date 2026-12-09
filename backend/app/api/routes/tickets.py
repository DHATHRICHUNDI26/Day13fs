from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_clock
from app.db import get_db
from app.schemas.ticket import TicketCreate, TicketRead, TicketUpdate
from app.services import tickets as ticket_service

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

DbDep = Annotated[Session, Depends(get_db)]
ClockDep = Annotated[datetime, Depends(get_clock)]


def _get_or_404(db: Session, ticket_id: int):
    ticket = ticket_service.get_ticket(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    return ticket


@router.get("", response_model=list[TicketRead])
def list_tickets(db: DbDep, now: ClockDep) -> list[TicketRead]:
    return ticket_service.list_tickets(db, now)


@router.post("", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreate, response: Response, db: DbDep, now: ClockDep) -> TicketRead:
    ticket = ticket_service.create_ticket(db, payload, now)
    response.headers["Location"] = f"/api/tickets/{ticket.id}"
    return ticket_service.to_read(ticket, now)


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket(ticket_id: int, db: DbDep, now: ClockDep) -> TicketRead:
    ticket = _get_or_404(db, ticket_id)
    return ticket_service.to_read(ticket, now)


@router.patch("/{ticket_id}", response_model=TicketRead)
def update_ticket(
    ticket_id: int, payload: TicketUpdate, db: DbDep, now: ClockDep
) -> TicketRead:
    ticket = _get_or_404(db, ticket_id)
    updated = ticket_service.update_ticket(db, ticket, payload, now)
    return ticket_service.to_read(updated, now)
