import json
from datetime import datetime
from typing import Any, Dict
from app.models.base import db, utc_now


class User(db.Model):
    """Legacy user profile record."""

    __tablename__ = "users"

    telegram_id = db.Column(db.BigInteger, primary_key=True)
    chat_id = db.Column(db.BigInteger, nullable=False, index=True)
    username = db.Column(db.String(128), nullable=True, index=True)
    first_name = db.Column(db.String(256), nullable=False, default="")
    last_name = db.Column(db.String(256), nullable=True)
    full_name = db.Column(db.String(512), nullable=True)
    language_code = db.Column(db.String(32), nullable=True)
    step = db.Column(db.Integer, nullable=False, default=0)
    extra_data = db.Column(db.Text, nullable=False, default="{}")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        full_name_calc = self.full_name or f"{self.first_name or ''} {self.last_name or ''}".strip()
        data: Dict[str, Any] = {
            "telegram_id": self.telegram_id,
            "chat_id": self.chat_id,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": full_name_calc,
            "language_code": self.language_code,
            "step": self.step,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if self.extra_data:
            try:
                extra = json.loads(self.extra_data)
                if isinstance(extra, dict):
                    for k, v in extra.items():
                        if k not in data:
                            data[k] = v
            except Exception:
                pass
        return data


class BotSetting(db.Model):
    """Legacy key-value system configuration."""

    __tablename__ = "bot_settings"

    key = db.Column(db.String(64), primary_key=True)
    value = db.Column(db.Text, nullable=False)


class MenuButton(db.Model):
    """Legacy dynamic inline message menu button model."""

    __tablename__ = "menu_buttons"

    id = db.Column(db.String(64), primary_key=True)
    text = db.Column(db.String(128), nullable=False)
    type = db.Column(db.String(32), nullable=False, default="action")
    value = db.Column(db.Text, nullable=False)
    url = db.Column(db.Text, nullable=True, default="")
    is_single_use = db.Column(db.Boolean, nullable=False, default=False)
    placement = db.Column(db.String(32), nullable=False, default="inline_message")
    row = db.Column(db.Integer, nullable=False, default=0)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    image_url = db.Column(db.Text, nullable=True, default="")
    parent_id = db.Column(db.String(64), nullable=True, default=None)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "type": self.type or "reply_text",
            "value": self.value or "",
            "url": self.url or "",
            "is_single_use": bool(getattr(self, "is_single_use", False)),
            "placement": getattr(self, "placement", "inline_message") or "inline_message",
            "row": self.row,
            "enabled": self.enabled,
            "sort_order": self.sort_order,
            "image_url": self.image_url or "",
            "parent_id": self.parent_id or "",
        }
