from collections.abc import Generator
from datetime import datetime

from app.db import utc_now


def get_clock() -> Generator[datetime, None, None]:
    """Injectable UTC clock. Tests override this dependency with a fixed time."""
    yield utc_now()
