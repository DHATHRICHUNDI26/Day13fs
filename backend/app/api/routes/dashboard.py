from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_clock
from app.db import get_db
from app.schemas.dashboard import DashboardSummary
from app.services.dashboard import summarize

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

DbDep = Annotated[Session, Depends(get_db)]
ClockDep = Annotated[datetime, Depends(get_clock)]


@router.get("/sla", response_model=DashboardSummary)
def get_sla_dashboard(db: DbDep, now: ClockDep) -> DashboardSummary:
    return summarize(db, now)
