from datetime import datetime
from typing import Any, Dict, Optional
from app.models.base import db, utc_now


class BotAccount(db.Model):
    """
    Telegram bot accounts configuration.
    Constraint: At any given time, at most one bot account is active (is_active=True).
    """

    __tablename__ = "bot_accounts"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(128), nullable=False)
    bot_token = db.Column(db.String(256), nullable=False, unique=True, index=True)
    bot_username = db.Column(db.String(128), nullable=True, index=True)
    bot_name = db.Column(db.String(128), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    @classmethod
    def get_active(cls) -> Optional["BotAccount"]:
        """Return the currently active BotAccount or None."""
        return cls.query.filter_by(is_active=True).first()

    @classmethod
    def activate(cls, bot_id: int) -> Optional["BotAccount"]:
        """
        Atomically activate the given bot and deactivate all others.
        Guarantees only one bot is active at any time.
        """
        target = db.session.get(cls, bot_id)
        if not target:
            return None

        # Deactivate all others
        cls.query.filter(cls.id != bot_id).update({"is_active": False}, synchronize_session="fetch")
        target.is_active = True
        target.updated_at = utc_now()
        db.session.commit()
        return target

    def to_dict(self, mask_token: bool = True) -> Dict[str, Any]:
        """Serialize bot account, optionally masking the sensitive token."""
        raw_token = self.bot_token or ""
        if mask_token and len(raw_token) > 12:
            masked = f"{raw_token[:6]}...{raw_token[-4:]}"
        else:
            masked = raw_token

        return {
            "id": self.id,
            "name": self.name,
            "bot_token": masked,
            "bot_token_raw": raw_token if not mask_token else None,
            "bot_username": self.bot_username or "",
            "bot_name": self.bot_name or "",
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
