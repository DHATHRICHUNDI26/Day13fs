import os
from collections.abc import Generator
from datetime import datetime, timezone

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./pytest.db"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.api.deps import get_clock  # noqa: E402
from app.db import Base, get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.testing import legacy_insert  # noqa: E402


class MutableClock:
    def __init__(self, now: datetime) -> None:
        self.now = now

    def set(self, now: datetime) -> None:
        self.now = now


@pytest.fixture
def clock() -> MutableClock:
    return MutableClock(datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc))


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(db_session: Session, clock: MutableClock) -> Generator[TestClient, None, None]:
    app = create_app(include_testing=True)

    def override_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            db_session.rollback()

    def override_clock() -> Generator[datetime, None, None]:
        yield clock.now

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_clock] = override_clock
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def client_without_testing(db_session: Session, clock: MutableClock) -> Generator[TestClient, None, None]:
    app = create_app(include_testing=False)

    def override_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            db_session.rollback()

    def override_clock() -> Generator[datetime, None, None]:
        yield clock.now

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_clock] = override_clock
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def insert_legacy(db_session: Session):
    def _insert(**kwargs):
        return legacy_insert(db_session, **kwargs)

    return _insert
