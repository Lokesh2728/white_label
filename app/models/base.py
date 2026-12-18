from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utc_now() -> datetime:
    """Return timezone-naive UTC datetime for consistent database timestamps."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
