from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.ticket import Priority, Status
from app.services.testing import FixtureValidationError, reset_tickets, seed_tickets

router = APIRouter(prefix="/api/testing", tags=["testing"])

DbDep = Annotated[Session, Depends(get_db)]


class SeedTicket(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    priority: Priority
    status: Status
    created_at: datetime
    resolved_at: datetime | None = None


class SeedResponse(BaseModel):
    created: int


@router.post("/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset(db: DbDep) -> Response:
    reset_tickets(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/seed", response_model=SeedResponse, status_code=status.HTTP_201_CREATED)
def seed(records: list[SeedTicket], db: DbDep) -> SeedResponse:
    try:
        created = seed_tickets(db, [record.model_dump() for record in records])
    except FixtureValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return SeedResponse(created=created)
