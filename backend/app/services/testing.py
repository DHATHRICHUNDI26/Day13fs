from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.schemas.ticket import Priority, Status
from app.services.sla import normalize_utc


class FixtureValidationError(ValueError):
    pass


def reset_tickets(db: Session) -> None:
    db.execute(delete(Ticket))
    db.commit()


def seed_tickets(db: Session, records: list[dict]) -> int:
    allowed = {"subject", "description", "priority", "status", "created_at", "resolved_at"}
    to_create: list[Ticket] = []
    for index, record in enumerate(records):
        unknown = set(record) - allowed
        if unknown:
            raise FixtureValidationError(f"Unknown seed fields: {sorted(unknown)}")

        subject = (record.get("subject") or "").strip()
        if not 1 <= len(subject) <= 200:
            raise FixtureValidationError(f"Seed record {index}: invalid subject")

        priority = record.get("priority")
        if priority not in {p.value for p in Priority}:
            raise FixtureValidationError(f"Seed record {index}: invalid priority")

        status = record.get("status")
        if status not in {s.value for s in Status}:
            raise FixtureValidationError(f"Seed record {index}: invalid status")

        created_at = normalize_utc(record.get("created_at"))
        if created_at is None:
            raise FixtureValidationError(f"Seed record {index}: created_at is required")

        resolved_at = normalize_utc(record.get("resolved_at"))
        if status == Status.resolved.value:
            if resolved_at is None:
                raise FixtureValidationError(
                    f"Seed record {index}: resolved status requires resolved_at"
                )
        elif resolved_at is not None:
            raise FixtureValidationError(
                f"Seed record {index}: non-resolved status forbids resolved_at"
            )

        if resolved_at is not None and resolved_at < created_at:
            raise FixtureValidationError(
                f"Seed record {index}: resolved_at cannot precede created_at"
            )

        description = record.get("description")
        if description is not None and len(description) > 5000:
            raise FixtureValidationError(f"Seed record {index}: description too long")

        to_create.append(
            Ticket(
                subject=subject,
                description=description,
                priority=priority,
                status=status,
                created_at=created_at,
                resolved_at=resolved_at,
                updated_at=created_at,
            )
        )

    db.add_all(to_create)
    db.commit()
    return len(to_create)


def legacy_insert(
    db: Session,
    *,
    subject: str,
    priority: str | None,
    status: str,
    created_at: datetime,
    resolved_at: datetime | None,
    description: str | None = None,
) -> Ticket:
    """Directly insert a row that bypasses API validation, for legacy-data tests."""
    ticket = Ticket(
        subject=subject,
        description=description,
        priority=priority,
        status=status,
        created_at=created_at,
        resolved_at=resolved_at,
        updated_at=created_at,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket
