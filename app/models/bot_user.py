from datetime import datetime
from typing import Any, Dict
from app.models.base import db, utc_now


class BotUser(db.Model):
    """
    Captured Telegram leads for the White Label Trading Platform.
    Stores user details captured silently on /start and user interactions.
    """

    __tablename__ = "bot_users"

    telegram_id = db.Column(db.BigInteger, primary_key=True)
    chat_id = db.Column(db.BigInteger, nullable=False, index=True)
    username = db.Column(db.String(128), nullable=True, index=True)
    first_name = db.Column(db.String(256), nullable=False, default="")
    last_name = db.Column(db.String(256), nullable=True)
    lead_status = db.Column(db.String(32), nullable=False, default="new", index=True)
    notes = db.Column(db.Text, nullable=True, default="")
    is_opted_out = db.Column(db.Boolean, nullable=False, default=False)

    start_time = db.Column(db.DateTime, nullable=False, default=utc_now)
    last_active_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    # Relationship to scheduled follow-up jobs
    jobs = db.relationship("FollowupJob", backref="user", cascade="all, delete-orphan", lazy="dynamic")

    @property
    def full_name(self) -> str:
        name = f"{self.first_name or ''} {self.last_name or ''}".strip()
        return name or "Anonymous Lead"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "telegram_id": self.telegram_id,
            "chat_id": self.chat_id,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "lead_status": "opted_out" if self.is_opted_out else (self.lead_status or "new"),
            "notes": self.notes or "",
            "is_opted_out": self.is_opted_out,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "last_active_at": self.last_active_at.isoformat() if self.last_active_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
