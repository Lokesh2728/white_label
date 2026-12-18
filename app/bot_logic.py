import html
import json
import logging
import re
import urllib.parse
from typing import Any, Dict, List, Optional
from app.followup_service import FollowupService
from app.models import (
    BotConfigSetting,
    BotUser,
    CampaignMessage,
    FollowupJob,
    MenuButton,
    ProcessedUpdate,
    User,
    UserEventLog,
    db,
    utc_now,
)
from app.services.keyboard_service import KeyboardService
from app.telegram_service import TelegramService

logger = logging.getLogger(__name__)


class BotLogic:
    """
    Interaction router for the White Label Trading Platform Telegram Bot.
    Handles /start onboarding, automatic lead capture, persistent bottom reply keyboard,
    dynamic menu button responses, and scheduled follow-up triggers.
    """

    def __init__(
        self,
        telegram_service: TelegramService,
        followup_service: Optional[FollowupService] = None,
        storage: Optional[Any] = None,
        config_service: Optional[Any] = None,
        support_username: str = "Loki2714",
        bot_username: str = "",
        bot_name: str = "White Label Trading Bot",
    ):
        self.telegram = telegram_service
        self.followup = followup_service or FollowupService(telegram_service)
        self.storage = storage
        self.config_service = config_service
        self.support_username = support_username.lstrip("@")
        self.bot_username = bot_username.lstrip("@")
        self.bot_name = bot_name

    def _get_setting(self, key: str, default: str = "") -> str:
        setting = db.session.get(BotConfigSetting, key)
        return setting.value.strip() if setting else default

    # -------------------------------------------------------------------------
    # Inbound Update Dispatcher
    # -------------------------------------------------------------------------
    def handle_update(self, update: Dict[str, Any]) -> bool:
        """Process inbound Telegram update with strict idempotency."""
        update_id = update.get("update_id")
        if not update_id:
            logger.warning("Received update without update_id.")
            return False

        if self._is_update_processed(update_id):
            logger.info(f"Duplicate update_id {update_id} skipped.")
            return True

        try:
            if "my_chat_member" in update:
                self._handle_my_chat_member(update["my_chat_member"])
            elif "callback_query" in update:
                self._handle_callback_query(update["callback_query"])
            elif "message" in update:
                self._handle_message(update["message"])
        finally:
            self._mark_update_processed(update_id)

        return True

    def _handle_my_chat_member(self, my_chat_member: Dict[str, Any]) -> None:
        """Handle user blocking or unblocking the bot in real time via my_chat_member update."""
        chat = my_chat_member.get("chat", {})
        from_user = my_chat_member.get("from", {})
        chat_id = chat.get("id") or from_user.get("id")
        if not chat_id:
            return

        new_chat_member = my_chat_member.get("new_chat_member", {})
        new_status = new_chat_member.get("status")

        user = db.session.get(BotUser, int(chat_id))
        now = utc_now()

        if new_status in ("kicked", "left"):
            # User blocked the bot
            if user:
                user.is_opted_out = True
                user.last_active_at = now
                user.updated_at = now

            # Cancel any pending follow-up jobs
            FollowupJob.query.filter(
                FollowupJob.telegram_id == int(chat_id),
                FollowupJob.status == "pending",
            ).update({"status": "cancelled", "error_details": "User blocked bot"}, synchronize_session=False)

            event = UserEventLog(
                telegram_id=int(chat_id),
                event_type="opt_out",
                details=json.dumps({"reason": "bot_blocked_by_user", "source": "my_chat_member"}),
            )
            db.session.add(event)
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()
            logger.info(f"User {chat_id} blocked the bot (my_chat_member: {new_status}). Auto-marked as opted out.")
        elif new_status in ("member", "administrator"):
            # User unblocked the bot
            if user:
                user.is_opted_out = False
                user.last_active_at = now
                user.updated_at = now

            event = UserEventLog(
                telegram_id=int(chat_id),
                event_type="unblock",
                details=json.dumps({"reason": "bot_unblocked_by_user", "source": "my_chat_member"}),
            )
            db.session.add(event)
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()
            logger.info(f"User {chat_id} unblocked the bot (my_chat_member: {new_status}). Set to active.")

    def _is_update_processed(self, update_id: int) -> bool:
        existing = db.session.get(ProcessedUpdate, update_id)
        return existing is not None

    def _mark_update_processed(self, update_id: int) -> None:
        try:
            if not db.session.get(ProcessedUpdate, update_id):
                db.session.add(ProcessedUpdate(update_id=update_id, processed_at=utc_now()))
                db.session.commit()
        except Exception:
            db.session.rollback()

    # -------------------------------------------------------------------------
    # Lead Profile Upsert
    # -------------------------------------------------------------------------
    def _upsert_bot_user(self, from_user: Dict[str, Any], chat_id: int) -> BotUser:
        """Silently capture lead profile details on every interaction without asking for phone number."""
        tg_id = int(from_user["id"])
        user = db.session.get(BotUser, tg_id)
        now = utc_now()

        first_name = from_user.get("first_name", "") or ""
        last_name = from_user.get("last_name")
        username = from_user.get("username")

        if not user:
            user = BotUser(
                telegram_id=tg_id,
                chat_id=chat_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                lead_status="new",
                is_opted_out=False,
                start_time=now,
                last_active_at=now,
                created_at=now,
                updated_at=now,
            )
            db.session.add(user)
        else:
            user.chat_id = chat_id
            if username:
                user.username = username
            if first_name:
                user.first_name = first_name
            if last_name:
                user.last_name = last_name
            user.last_active_at = now
            user.updated_at = now

        # Maintain legacy User table for compatibility
        legacy = db.session.get(User, tg_id)
        if not legacy:
            legacy = User(
                telegram_id=tg_id,
                chat_id=chat_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                created_at=now,
                updated_at=now,
            )
            db.session.add(legacy)
        else:
            legacy.chat_id = chat_id
            legacy.username = username
            legacy.first_name = first_name
            legacy.last_name = last_name
            legacy.updated_at = now

        db.session.commit()
        return user

    # -------------------------------------------------------------------------
    # Message Handling
    # -------------------------------------------------------------------------
    def _handle_message(self, message: Dict[str, Any]) -> None:
        from_user = message.get("from")
        chat = message.get("chat")
        text_content = (message.get("text") or message.get("caption") or "").strip()

        if not from_user or not chat:
            return

        chat_id = chat["id"]
        user = self._upsert_bot_user(from_user, chat_id)
        normalized = text_content.lower().strip()

        # Commands
        if normalized.startswith("/start"):
            self._cmd_start(user, chat_id)
            return

        if normalized in ("/stop", "/optout", "/unsubscribe"):
            self._cmd_stop(user, chat_id)
            return

        if normalized in ("/help", "/support", "/contact"):
            self._cmd_contact(user, chat_id)
            return

        if normalized in ("/pricing", "/plans"):
            self._send_pricing_plan(user, chat_id)
            return

        if normalized in ("/id", "/myid", "/chatid", "/whoami"):
            self.telegram.send_message(
                chat_id=chat_id,
                text=(
                    f"🆔 <b>Your Telegram Information</b>\n\n"
                    f"• <b>Telegram ID:</b> <code>{user.telegram_id}</code>\n"
                    f"• <b>Chat ID:</b> <code>{chat_id}</code>\n"
                    f"• <b>Username:</b> @{user.username or 'none'}\n\n"
                    f"💡 <i>Tip for Admin: Copy your Chat ID <code>{chat_id}</code> and paste it into "
                    f"Dashboard &gt; Settings &gt; <b>Admin Telegram Chat ID</b> to receive instant alerts "
                    f"whenever leads reply to this bot!</i>"
                ),
                parse_mode="HTML",
            )
            return

        # Check if message is a direct reply from Admin to a forwarded lead notification
        settings = self.followup.get_global_settings()
        admin_chat_id_setting = str(settings.get("admin_telegram_chat_id") or "").strip()
        reply_to = message.get("reply_to_message")
        if admin_chat_id_setting and str(chat_id) == admin_chat_id_setting and reply_to:
            orig_text = reply_to.get("text") or reply_to.get("caption") or ""
            match = re.search(r"(?:Telegram ID|ID):\s*<code>?(\d+)</code>?", orig_text)
            if match:
                target_tg_id = int(match.group(1))
                target_user = db.session.get(BotUser, target_tg_id)
                if target_user and text_content:
                    send_res = self.telegram.send_message(
                        chat_id=target_user.chat_id,
                        text=text_content,
                        reply_markup=KeyboardService.build_reply_keyboard(),
                    )
                    if send_res:
                        db.session.add(UserEventLog(
                            telegram_id=target_tg_id,
                            event_type="admin_dm",
                            details=json.dumps({"text": text_content, "source": "telegram_admin_reply"}),
                        ))
                        target_user.last_active_at = utc_now()
                        db.session.commit()
                        self.telegram.send_message(
                            chat_id=chat_id,
                            text=f"✅ Reply delivered to <b>{html.escape(target_user.full_name or 'Lead')}</b>!",
                            parse_mode="HTML",
                        )
                        return
                    else:
                        self.telegram.send_message(
                            chat_id=chat_id,
                            text=f"❌ Delivery failed: {getattr(self.telegram, 'last_error', 'Unknown error')}",
                            parse_mode="HTML",
                        )
                        return

        # Ignore clicks on disabled light-grey buttons (no response)
        if "▫️" in text_content or text_content.startswith("▫️"):
            return

        # Check for dynamic menu buttons
        menu_buttons = MenuButton.query.filter_by(enabled=True).all()
        for btn in menu_buttons:
            btn_clean = btn.text.strip().lower()
            if (
                btn_clean == normalized
                or (btn.text.strip() and btn.text.strip() in text_content)
                or (btn_clean in normalized and "▫️" in text_content)
            ):
                self._handle_menu_button_press(user, chat_id, btn)
                return

        # Detect non-text message content
        captured_text = text_content
        if not captured_text:
            if message.get("photo"):
                captured_text = "[Sent a photo]"
            elif message.get("voice"):
                captured_text = "[Sent a voice note]"
            elif message.get("document"):
                doc_name = message.get("document", {}).get("file_name", "document")
                captured_text = f"[Sent a document: {doc_name}]"
            elif message.get("video"):
                captured_text = "[Sent a video]"

        if not captured_text:
            return

        # Log arbitrary user chat message
        event = UserEventLog(
            telegram_id=user.telegram_id,
            event_type="user_chat",
            details=json.dumps({"text": captured_text[:4000]}),
        )
        db.session.add(event)
        user.last_active_at = utc_now()
        db.session.commit()

        # Forward user message to Admin Telegram if configured
        if admin_chat_id_setting and str(chat_id) != admin_chat_id_setting:
            try:
                admin_cid = int(admin_chat_id_setting)
                user_name = html.escape(user.full_name or "Anonymous Lead")
                username_text = f"@{user.username}" if user.username else "No username"
                escaped_content = html.escape(captured_text)
                dm_link = f"https://t.me/{user.username}" if user.username else ""

                forward_msg = (
                    f"📩 <b>New Message from Lead!</b>\n\n"
                    f"👤 <b>Lead:</b> {user_name}\n"
                    f"📱 <b>Username:</b> {username_text}\n"
                    f"🆔 <b>Telegram ID:</b> <code>{user.telegram_id}</code>\n\n"
                    f"💬 <b>Message:</b>\n"
                    f"<i>\"{escaped_content}\"</i>\n\n"
                    f"✍️ <i>Reply directly to this notification message to respond to this lead!</i>"
                )
                if dm_link:
                    forward_msg += f"\n🔗 <a href=\"{dm_link}\">Open 1-on-1 Chat in Telegram</a>"

                self.telegram.send_message(
                    chat_id=admin_cid,
                    text=forward_msg,
                    parse_mode="HTML",
                )
            except Exception as e:
                logger.warning(f"Could not forward lead message to admin {admin_chat_id_setting}: {e}")

    def _handle_menu_button_press(self, user: BotUser, chat_id: int, button: MenuButton) -> None:
        """Handle user clicking a dynamic bottom keyboard button (with optional URL redirect & single-use check)."""
        settings = self.followup.get_global_settings()
        support_username = settings.get("support_telegram_username", self.support_username).lstrip("@")
        first_name = user.first_name or "there"

        # Check if button is marked single-use
        is_single_use = bool(getattr(button, "is_single_use", False)) or (button.id == "btn_pricing")
        if is_single_use:
            already_clicked = UserEventLog.query.filter_by(
                telegram_id=user.telegram_id,
                event_type="button_click",
                details=button.id,
            ).first()
            if already_clicked:
                # Disabled: silent ignore, send no response
                return

            # Record single-use click event
            db.session.add(UserEventLog(
                telegram_id=user.telegram_id,
                event_type="button_click",
                details=button.id,
            ))
            db.session.commit()

        # If pricing button is clicked, cancel the 2-minute automated pricing message!
        if (
            "pricing" in button.id.lower()
            or "price" in button.text.lower()
            or "pricing" in (button.value or "").lower()
        ):
            self._send_pricing_plan(user, chat_id)
            return

        raw_url = (getattr(button, "url", None) or "").strip()
        target_url = raw_url.replace("{support_username}", support_username)

        response_text = button.value or ""
        if not response_text and target_url:
            response_text = f"👉 Click below to open <b>{html.escape(button.text)}</b>:"

        response_text = (
            response_text.replace("{support_username}", support_username)
            .replace("{first_name}", html.escape(first_name))
        )

        # If button has a URL, attach 1-click inline redirect button
        if target_url:
            inline_btn_title = f"🔗 Open {button.text} ↗️" if not any(w in button.text.lower() for w in ("http", "link", "🔗", "open")) else "👉 Open Link ↗️"
            is_web_app = (getattr(button, "type", "") == "web_app")
            inline_markup = KeyboardService.build_inline_url_keyboard(
                button_text=inline_btn_title,
                url=target_url,
                is_web_app=is_web_app,
            )
            self.telegram.send_message(
                chat_id=chat_id,
                text=response_text,
                parse_mode="HTML",
                reply_markup=inline_markup,
            )
        else:
            inline_markup = KeyboardService.build_inline_url_keyboard(
                button_text=f"📞 Contact Sales @{support_username} ↗️",
                url=f"https://t.me/{support_username}",
            )
            self.telegram.send_message(
                chat_id=chat_id,
                text=response_text,
                parse_mode="HTML",
                reply_markup=inline_markup,
            )

    # -------------------------------------------------------------------------
    # Core Flow Handlers
    # -------------------------------------------------------------------------
    def _cmd_start(self, user: BotUser, chat_id: int) -> None:
        """
        Handle /start command:
        1. Capture lead silently.
        2. Deliver Message 1 (Welcome + White Label Platforms Overview).
        3. Attach persistent bottom Reply Keyboard.
        4. Schedule follow-up Message 2 (Pricing Plans after 2 minutes).
        """
        logger.info(f"Lead {user.telegram_id} initiated /start. Delivering Message 1...")
        user.is_opted_out = False
        user.updated_at = utc_now()
        db.session.commit()

        event = UserEventLog(telegram_id=user.telegram_id, event_type="start")
        db.session.add(event)
        db.session.commit()

        # 1. Fetch Message 1
        msg1 = CampaignMessage.query.filter_by(step_number=1).first()
        settings = self.followup.get_global_settings()
        support_username = settings.get("support_telegram_username", self.support_username).lstrip("@")
        first_name = user.first_name or "there"

        from app.seed_data import MESSAGE_1_TEXT
        welcome_text = (msg1.message_text if msg1 and msg1.message_text else MESSAGE_1_TEXT)
        formatted_text = (
            welcome_text.replace("{first_name}", html.escape(first_name))
            .replace("{support_username}", support_username)
        )

        # Build inline keyboard buttons attached directly underneath Message 1
        inline_markup = KeyboardService.build_inline_keyboard(telegram_id=user.telegram_id)

        # Send Message 1
        media_type = (msg1.media_type if msg1 else "none") or "none"
        media_urls = (msg1.media_urls if msg1 else "") or ""

        delivered = False
        if media_type in ("photo", "image") and media_urls:
            delivered = self.telegram.send_photo(
                chat_id=chat_id,
                photo=media_urls,
                caption=formatted_text,
                parse_mode="HTML",
                reply_markup=inline_markup,
            )
        elif media_type == "video" and media_urls:
            delivered = self.telegram.send_video(
                chat_id=chat_id,
                video=media_urls,
                caption=formatted_text,
                parse_mode="HTML",
                reply_markup=inline_markup,
            )

        if not delivered:
            self.telegram.send_message(
                chat_id=chat_id,
                text=formatted_text,
                parse_mode="HTML",
                reply_markup=inline_markup,
            )

        # 2. Schedule Message 2 (Pricing Plans after 2 minutes)
        self.followup.schedule_user_followups(user.telegram_id, start_time=utc_now())

    def _cmd_stop(self, user: BotUser, chat_id: int) -> None:
        """Handle /stop or /optout: cancel follow-ups."""
        user.is_opted_out = True
        user.lead_status = "opted_out"
        user.updated_at = utc_now()
        db.session.commit()

        self.followup.cancel_user_followups(user.telegram_id, reason="user_opted_out")

        event = UserEventLog(telegram_id=user.telegram_id, event_type="opt_out")
        db.session.add(event)
        db.session.commit()

        self.telegram.send_message(
            chat_id,
            "🛑 <b>You have opted out of automated notifications.</b>\n\n"
            "All scheduled reminders have been cancelled. If you wish to restart or view the platforms again, simply send /start at any time.",
            parse_mode="HTML",
            reply_markup=None,
        )

    def _cmd_contact(self, user: BotUser, chat_id: int) -> None:
        """Send Connect With Team info."""
        settings = self.followup.get_global_settings()
        support_username = settings.get("support_telegram_username", self.support_username).lstrip("@")
        prefilled = "Hi, I've gone through the demos and pricing, and I'm quite interested in the platform. I'd like to know how to get started. Could you guide me through the next steps?"
        support_url = f"https://t.me/{support_username}?text={urllib.parse.quote(prefilled)}"
        contact_text = (
            "📞 <b>Connect With Team & Schedule Walkthrough</b>\n\n"
            "Ready to launch your own White Label trading platform?\n\n"
            f"👉 Chat directly with our support team: <b>@{support_username}</b>\n"
            f"🔗 Direct link: {support_url}\n\n"
            "We are available for personal demos, server setup guidance, and commercial onboarding."
        )
        inline_markup = KeyboardService.build_inline_url_keyboard(
            button_text=f"💬 Chat with Support @{support_username} ↗️",
            url=support_url,
        )
        self.telegram.send_message(chat_id, contact_text, parse_mode="HTML", reply_markup=inline_markup)

    def _send_pricing_plan(self, user: BotUser, chat_id: int) -> None:
        """Send pricing plans message on demand with inline buttons attached."""
        # Cancel the 2-minute automated pricing follow-up so user does not get duplicate
        self.followup.cancel_user_followups(user.telegram_id, reason="pricing_already_viewed", step_number=2)

        settings = self.followup.get_global_settings()
        support_username = settings.get("support_telegram_username", self.support_username).lstrip("@")
        from app.seed_data import MESSAGE_2_TEXT

        msg2 = CampaignMessage.query.filter_by(step_number=2).first()
        pricing_text = (msg2.message_text if msg2 and msg2.message_text else MESSAGE_2_TEXT)
        formatted_text = pricing_text.replace("{support_username}", support_username)

        pricing_prefilled = "Hi, I've gone through the demos and pricing, and I'm quite interested in the platform. I'd like to know how to get started. Could you guide me through the next steps?"
        support_url = f"https://t.me/{support_username}?text={urllib.parse.quote(pricing_prefilled)}"

        inline_markup = {
            "inline_keyboard": [
                [{"text": f"📞 Connect With Team ↗️", "url": support_url}],
            ]
        }
        self.telegram.send_message(chat_id, formatted_text, parse_mode="HTML", reply_markup=inline_markup)

    def _handle_callback_query(self, callback_query: Dict[str, Any]) -> None:
        """Handle inline button callback queries (supports 1-click single-use auto-disable)."""
        query_id = callback_query.get("id")
        from_user = callback_query.get("from", {})
        msg = callback_query.get("message", {})
        chat = msg.get("chat", {})
        chat_id = chat.get("id") or from_user.get("id")
        message_id = msg.get("message_id")
        data = (callback_query.get("data") or "").strip()

        if not chat_id:
            return

        user = self._upsert_bot_user(from_user, chat_id)

        # 1. Clicks on already disabled buttons: inert, no response or brief notification
        if data == "noop":
            if query_id:
                self.telegram.answer_callback_query(
                    query_id,
                    # text="🔒 This option has already been selected.",
                    show_alert=False,
                )
            return

        # 2. Dynamic button callbacks (btn:<id>)
        if data.startswith("btn:"):
            btn_id = data.split(":", 1)[1]
            button = db.session.get(MenuButton, btn_id)
            if not button:
                if query_id:
                    self.telegram.answer_callback_query(query_id)
                return

            # Cancel 2-minute automated pricing message if pricing button was clicked early
            if (
                "pricing" in button.id.lower()
                or "price" in button.text.lower()
                or "pricing" in (button.value or "").lower()
            ):
                self.followup.cancel_user_followups(user.telegram_id, reason="pricing_already_viewed", step_number=2)

            is_single_use = bool(getattr(button, "is_single_use", False)) or (button.id == "btn_pricing")

            if is_single_use:
                already_clicked = UserEventLog.query.filter_by(
                    telegram_id=user.telegram_id,
                    event_type="button_click",
                    details=button.id,
                ).first()
                if already_clicked:
                    if query_id:
                        self.telegram.answer_callback_query(
                            query_id,
                            # text="🔒 This option has already been selected.",
                            show_alert=False,
                        )
                    if message_id and msg.get("reply_markup"):
                        self._disable_inline_button_on_message(
                            chat_id=chat_id,
                            message_id=message_id,
                            reply_markup=msg["reply_markup"],
                            button_id=button.id,
                            button_text=button.text,
                        )
                    return

                # Record first click
                db.session.add(
                    UserEventLog(
                        telegram_id=user.telegram_id,
                        event_type="button_click",
                        details=button.id,
                    )
                )
                db.session.commit()

                # Dismiss loading indicator
                if query_id:
                    self.telegram.answer_callback_query(query_id)

                # Permanently disable button in the message in-place
                if message_id and msg.get("reply_markup"):
                    self._disable_inline_button_on_message(
                        chat_id=chat_id,
                        message_id=message_id,
                        reply_markup=msg["reply_markup"],
                        button_id=button.id,
                        button_text=button.text,
                    )
            else:
                # Normal reusable button
                db.session.add(
                    UserEventLog(
                        telegram_id=user.telegram_id,
                        event_type="button_click",
                        details=button.id,
                    )
                )
                db.session.commit()
                if query_id:
                    self.telegram.answer_callback_query(query_id)

            # Deliver response / URL redirect
            if button.id == "btn_pricing" or "pricing" in button.id.lower():
                self._send_pricing_plan(user, chat_id)
            else:
                self._deliver_button_response(user, chat_id, button)
            return

        # Fallback acknowledgment
        if query_id:
            self.telegram.answer_callback_query(query_id)

    def _disable_inline_button_on_message(
        self,
        chat_id: int | str,
        message_id: int,
        reply_markup: Dict[str, Any],
        button_id: str,
        button_text: str,
    ) -> None:
        """Edit message reply markup in-place to permanently disable single-use inline button."""
        inline_keyboard = reply_markup.get("inline_keyboard", [])
        if not inline_keyboard:
            return

        target_callback = f"btn:{button_id}"
        clean_text = (
            button_text.replace("🔒", "")
            .replace("▫️", "")
            .replace("(Disabled)", "")
            .replace("(disabled)", "")
            .strip()
        )
        disabled_label = f"{clean_text}"

        updated_rows = []
        changed = False

        for row in inline_keyboard:
            new_row = []
            for b in row:
                if b.get("callback_data") == target_callback:
                    new_btn = {"text": disabled_label, "callback_data": "noop"}
                    new_row.append(new_btn)
                    changed = True
                else:
                    new_row.append(b)
            updated_rows.append(new_row)

        if changed:
            self.telegram.edit_message_reply_markup(
                chat_id=chat_id,
                message_id=message_id,
                reply_markup={"inline_keyboard": updated_rows},
            )

    def _deliver_button_response(self, user: BotUser, chat_id: int, button: MenuButton) -> None:
        """Send automated response or 1-click URL button for button press."""
        settings = self.followup.get_global_settings()
        support_username = settings.get("support_telegram_username", self.support_username).lstrip("@")
        first_name = user.first_name or "there"

        raw_url = (getattr(button, "url", None) or "").strip()
        target_url = raw_url.replace("{support_username}", support_username)

        response_text = button.value or ""
        if not response_text and target_url:
            response_text = f"👉 Click below to open <b>{html.escape(button.text)}</b>:"

        response_text = (
            response_text.replace("{support_username}", support_username)
            .replace("{first_name}", html.escape(first_name))
        )

        if target_url:
            inline_btn_title = (
                f"🔗 Open {button.text} ↗️"
                if not any(w in button.text.lower() for w in ("http", "link", "🔗", "open"))
                else "👉 Open Link ↗️"
            )
            is_web_app = getattr(button, "type", "") == "web_app"
            inline_markup = KeyboardService.build_inline_url_keyboard(
                button_text=inline_btn_title,
                url=target_url,
                is_web_app=is_web_app,
            )
            self.telegram.send_message(
                chat_id=chat_id,
                text=response_text,
                parse_mode="HTML",
                reply_markup=inline_markup,
            )
        elif response_text:
            prefilled = "Hi, I've gone through the demos and pricing, and I'm quite interested in the platform. I'd like to know how to get started. Could you guide me through the next steps?"
            support_url = f"https://t.me/{support_username}?text={urllib.parse.quote(prefilled)}"
            inline_markup = KeyboardService.build_inline_url_keyboard(
                button_text=f"📞 Connect With Team @{support_username} ↗️",
                url=support_url,
            )
            self.telegram.send_message(
                chat_id=chat_id,
                text=response_text,
                parse_mode="HTML",
                reply_markup=inline_markup,
            )
