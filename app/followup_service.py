import json
import logging
import urllib.parse
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from flask import current_app
from app.models import (
    BotConfigSetting,
    BotMessageLog,
    BotUser,
    CampaignMessage,
    FollowupJob,
    UserEventLog,
    db,
    utc_now,
)
from app.services.keyboard_service import KeyboardService
from app.telegram_service import TelegramService

logger = logging.getLogger(__name__)


class FollowupService:
    """
    Manages follow-up job scheduling, atomic claiming, and message dispatch.
    """

    def __init__(self, telegram_service: Optional[TelegramService] = None, app=None):
        self.telegram = telegram_service
        self.app = app

    def _get_setting(self, key: str, default: str = "") -> str:
        """Fetch global configuration setting value."""
        setting = db.session.get(BotConfigSetting, key)
        return setting.value.strip() if setting else default

    def get_global_settings(self) -> Dict[str, str]:
        """Fetch all global configuration settings as a dict."""
        settings = BotConfigSetting.query.all()
        return {s.key: s.value for s in settings}

    def update_global_setting(self, key: str, value: str) -> None:
        """Upsert a global configuration setting."""
        setting = db.session.get(BotConfigSetting, key)
        if not setting:
            setting = BotConfigSetting(key=key, value=str(value).strip())
            db.session.add(setting)
        else:
            setting.value = str(value).strip()
        db.session.commit()

    # -------------------------------------------------------------------------
    # Scheduling & Cancellation
    # -------------------------------------------------------------------------
    def schedule_user_followups(self, telegram_id: int, start_time: Optional[datetime] = None) -> List[FollowupJob]:
        """
        Schedule follow-up messages for a lead (e.g. Message 2 after 2 minutes).
        Skips immediate step 1 since it is delivered synchronously on /start.
        """
        user = db.session.get(BotUser, telegram_id)
        if not user or user.is_opted_out:
            return []

        if not start_time:
            start_time = utc_now()

        # 1. Cancel any existing pending follow-ups for this user
        self.cancel_user_followups(telegram_id, reason="rescheduled_on_start")

        # 2. Fetch active follow-up messages (step >= 2 or delay > 0)
        messages = (
            CampaignMessage.query.filter(
                CampaignMessage.is_active == True,  # noqa: E712
                db.or_(CampaignMessage.step_number >= 2, CampaignMessage.delay_minutes > 0, CampaignMessage.delay_seconds > 0),
            )
            .order_by(CampaignMessage.step_number.asc())
            .all()
        )

        scheduled_jobs = []
        for msg in messages:
            delay_sec = (msg.delay_minutes * 60) + (msg.delay_seconds or 0)
            run_time = start_time + timedelta(seconds=delay_sec)
            job = FollowupJob(
                telegram_id=telegram_id,
                step_number=msg.step_number,
                message_id=msg.id,
                scheduled_at=run_time,
                status="pending",
                created_at=utc_now(),
                updated_at=utc_now(),
            )
            db.session.add(job)
            scheduled_jobs.append(job)

        db.session.commit()
        logger.info(f"Scheduled {len(scheduled_jobs)} follow-up job(s) for telegram_id={telegram_id}")
        return scheduled_jobs

    def cancel_user_followups(
        self,
        telegram_id: int,
        reason: str = "opt_out",
        step_number: Optional[int] = None,
    ) -> int:
        """Atomically cancel pending follow-up jobs for a user (optionally filtered by step_number)."""
        query = FollowupJob.query.filter(
            FollowupJob.telegram_id == telegram_id,
            FollowupJob.status == "pending",
        )
        if step_number is not None:
            query = query.filter(FollowupJob.step_number == step_number)

        affected = query.update(
            {
                FollowupJob.status: "cancelled",
                FollowupJob.error_details: f"Cancelled: {reason}",
                FollowupJob.updated_at: utc_now(),
            },
            synchronize_session=False,
        )
        db.session.commit()
        if affected > 0:
            logger.info(f"Cancelled {affected} pending jobs for telegram_id={telegram_id} (reason: {reason}, step={step_number})")
        return affected

    # -------------------------------------------------------------------------
    # Due Jobs & Atomic Execution
    # -------------------------------------------------------------------------
    def get_due_jobs(self, limit: int = 50) -> List[FollowupJob]:
        """Find pending jobs ready for execution."""
        now = utc_now()
        return (
            FollowupJob.query.filter(FollowupJob.status == "pending", FollowupJob.scheduled_at <= now)
            .order_by(FollowupJob.scheduled_at.asc())
            .limit(limit)
            .all()
        )

    def process_due_jobs(self, limit: int = 50) -> Dict[str, int]:
        """Fetch and execute all due follow-up jobs."""
        due_jobs = self.get_due_jobs(limit=limit)
        results = {"processed": 0, "sent": 0, "cancelled": 0, "failed": 0}

        for job in due_jobs:
            results["processed"] += 1
            status = self.execute_single_job(job.id)
            if status == "sent":
                results["sent"] += 1
            elif status == "cancelled":
                results["cancelled"] += 1
            elif status == "failed":
                results["failed"] += 1

        return results

    def execute_single_job(self, job_id: int) -> str:
        """
        Atomically claim and process a single follow-up job.
        Guarantees idempotency and prevents duplicate message delivery.
        """
        now = utc_now()

        # 1. Atomic claim: update status='processing' only if still 'pending'
        claimed = (
            FollowupJob.query.filter(FollowupJob.id == job_id, FollowupJob.status == "pending")
            .update(
                {FollowupJob.status: "processing", FollowupJob.updated_at: now},
                synchronize_session=False,
            )
        )
        db.session.commit()

        if claimed == 0:
            return "skipped"

        job = db.session.get(FollowupJob, job_id)
        if not job:
            return "skipped"

        # 2. Check user status
        user = db.session.get(BotUser, job.telegram_id)
        if not user or user.is_opted_out:
            job.status = "cancelled"
            job.error_details = "User missing or opted out"
            job.updated_at = utc_now()
            db.session.commit()
            return "cancelled"

        # 3. Fetch Message Content
        msg = job.message
        if not msg or not msg.is_active:
            job.status = "cancelled"
            job.error_details = "Message definition missing or deactivated"
            job.updated_at = utc_now()
            db.session.commit()
            return "cancelled"

        # 4. Format Text
        settings = self.get_global_settings()
        support_username = settings.get("support_telegram_username", "Loki2714").lstrip("@")
        first_name = user.first_name or "there"

        formatted_text = (
            msg.message_text.replace("{first_name}", first_name)
            .replace("{support_username}", support_username)
        )

        # Attach inline message buttons directly to the message
        pricing_prefilled = "Hi, I've gone through the demos and pricing, and I'm quite interested in the platform. I'd like to know how to get started. Could you guide me through the next steps?"
        support_url = f"https://t.me/{support_username}?text={urllib.parse.quote(pricing_prefilled)}"
        reply_markup = {
            "inline_keyboard": [
                [{"text": f"📞 Connect With Team ↗️", "url": support_url}],
            ]
        }

        # 5. Dispatch via Telegram API
        if not self.telegram:
            logger.warning(f"No telegram_service provided. Cannot send job {job_id}.")
            job.status = "failed"
            job.error_details = "TelegramService not available"
            job.updated_at = utc_now()
            db.session.commit()
            return "failed"

        success = False
        media_type = (msg.media_type or "none").lower()
        media_urls = (msg.media_urls or "").strip()

        if media_type in ("photo", "image") and media_urls:
            success = self.telegram.send_photo(
                chat_id=user.chat_id,
                photo=media_urls,
                caption=formatted_text,
                parse_mode="HTML",
                reply_markup=reply_markup,
            )
        elif media_type == "video" and media_urls:
            success = self.telegram.send_video(
                chat_id=user.chat_id,
                video=media_urls,
                caption=formatted_text,
                parse_mode="HTML",
                reply_markup=reply_markup,
            )
        else:
            success = self.telegram.send_message(
                chat_id=user.chat_id,
                text=formatted_text,
                parse_mode="HTML",
                reply_markup=reply_markup,
            )

        sent_msg_id = getattr(self.telegram, "last_sent_message_id", None)

        if success:
            job.status = "sent"
            job.sent_at = utc_now()
            job.updated_at = utc_now()

            log = BotMessageLog(
                telegram_id=user.telegram_id,
                telegram_message_id=sent_msg_id,
                step_number=job.step_number,
                status="delivered",
                error_details="",
            )
            event = UserEventLog(
                telegram_id=user.telegram_id,
                event_type="followup_delivered",
                details=json.dumps({"step_number": job.step_number, "job_id": job.id}),
            )
            db.session.add(log)
            db.session.add(event)
            db.session.commit()
            logger.info(f"Follow-up step {job.step_number} successfully delivered to {user.telegram_id}")
            return "sent"
        else:
            is_blocked = (
                getattr(self.telegram, "last_is_blocked", False)
                or "blocked by the user" in getattr(self.telegram, "last_error", "").lower()
                or "user is deactivated" in getattr(self.telegram, "last_error", "").lower()
            )

            if is_blocked:
                user.is_opted_out = True
                user.updated_at = utc_now()

                job.status = "cancelled"
                job.error_details = "User blocked bot (HTTP 403 Forbidden)"
                job.updated_at = utc_now()

                # Cancel any remaining pending jobs for this user
                FollowupJob.query.filter(
                    FollowupJob.telegram_id == user.telegram_id,
                    FollowupJob.status == "pending",
                ).update({"status": "cancelled", "error_details": "User blocked bot"}, synchronize_session=False)

                event = UserEventLog(
                    telegram_id=user.telegram_id,
                    event_type="opt_out",
                    details=json.dumps({"reason": "bot_blocked_by_user", "step": job.step_number}),
                )
                db.session.add(event)
                db.session.commit()
                logger.info(f"User {user.telegram_id} blocked bot. Automatically opted out and cancelled pending follow-up jobs.")
                return "cancelled"

            job.retry_count += 1
            if job.retry_count < 3:
                job.status = "pending"
                job.scheduled_at = utc_now() + timedelta(minutes=2)
                job.error_details = f"Retry {job.retry_count}: Telegram API delivery failed"
            else:
                job.status = "failed"
                job.error_details = "Permanent delivery failure after 3 retries"

            job.updated_at = utc_now()
            log = BotMessageLog(
                telegram_id=user.telegram_id,
                telegram_message_id=None,
                step_number=job.step_number,
                status="failed",
                error_details=job.error_details,
            )
            db.session.add(log)
            db.session.commit()
            logger.error(f"Failed delivering step {job.step_number} to {user.telegram_id}: {job.error_details}")
            return "failed"
