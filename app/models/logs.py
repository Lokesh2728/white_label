from datetime import datetime
from typing import Any, Dict
from app.models.base import db, utc_now


class UserEventLog(db.Model):
    """Event log for chronological history of user actions."""

    __tablename__ = "user_event_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    telegram_id = db.Column(db.BigInteger, nullable=False, index=True)
    event_type = db.Column(db.String(64), nullable=False, index=True)
    details = db.Column(db.Text, nullable=True, default="{}")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "telegram_id": self.telegram_id,
            "event_type": self.event_type,
            "details": self.details,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class BotMessageLog(db.Model):
    """Audit trail of Telegram API message delivery attempts."""

    __tablename__ = "bot_message_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    telegram_id = db.Column(db.BigInteger, nullable=False, index=True)
    telegram_message_id = db.Column(db.BigInteger, nullable=True)
    step_number = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(32), nullable=False, default="delivered", index=True)
    error_details = db.Column(db.Text, nullable=True, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)


class ProcessedUpdate(db.Model):
    """Track processed Telegram update IDs to guarantee idempotent deduplication."""

    __tablename__ = "processed_updates"

    update_id = db.Column(db.BigInteger, primary_key=True)
    processed_at = db.Column(db.DateTime, nullable=False, default=utc_now)
