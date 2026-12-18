from datetime import datetime
from typing import Any, Dict
from app.models.base import db, utc_now


class CampaignMessage(db.Model):
    """
    Configurable onboarding and follow-up sequence messages.
    Step 1: Immediate on /start.
    Step 2: Follow-up after 2 minutes (Pricing Plans).
    Admins can modify timing, copy, media, or add additional steps live from the dashboard.
    """

    __tablename__ = "campaign_messages"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    step_number = db.Column(db.Integer, nullable=False, index=True)
    title = db.Column(db.String(128), nullable=False)
    delay_minutes = db.Column(db.Integer, nullable=False, default=0)
    delay_seconds = db.Column(db.Integer, nullable=False, default=0)
    message_text = db.Column(db.Text, nullable=False)

    # Media options: none, photo, video
    media_type = db.Column(db.String(32), nullable=False, default="none")
    media_urls = db.Column(db.Text, nullable=True, default="")

    is_active = db.Column(db.Boolean, nullable=False, default=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "step_number": self.step_number,
            "title": self.title,
            "delay_minutes": self.delay_minutes,
            "delay_seconds": self.delay_seconds if self.delay_seconds is not None else 0,
            "message_text": self.message_text,
            "media_type": self.media_type or "none",
            "media_urls": self.media_urls or "",
            "is_active": self.is_active,
            "sort_order": self.sort_order,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class FollowupJob(db.Model):
    """
    Scheduled message jobs in the database.
    Background scheduler checks for due jobs where status='pending' and scheduled_at <= NOW().
    """

    __tablename__ = "followup_jobs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    telegram_id = db.Column(
        db.BigInteger,
        db.ForeignKey("bot_users.telegram_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_number = db.Column(db.Integer, nullable=False, index=True)
    message_id = db.Column(
        db.Integer,
        db.ForeignKey("campaign_messages.id", ondelete="SET NULL"),
        nullable=True,
    )
    scheduled_at = db.Column(db.DateTime, nullable=False, index=True)

    # status: pending, processing, sent, cancelled, failed
    status = db.Column(db.String(32), nullable=False, default="pending", index=True)
    sent_at = db.Column(db.DateTime, nullable=True)
    retry_count = db.Column(db.Integer, nullable=False, default=0)
    error_details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    message = db.relationship("CampaignMessage", lazy="joined")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "telegram_id": self.telegram_id,
            "step_number": self.step_number,
            "message_id": self.message_id,
            "message_title": self.message.title if self.message else f"Step {self.step_number}",
            "scheduled_at": self.scheduled_at.isoformat() if self.scheduled_at else None,
            "status": self.status,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "retry_count": self.retry_count,
            "error_details": self.error_details,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
