import logging
from typing import Any, Dict, List, Optional, Tuple
from app.models.base import db, utc_now
from app.models.bot_account import BotAccount

logger = logging.getLogger(__name__)


class BotManagerService:
    """Service to handle BotAccount CRUD, Telegram token verification, and single-active switching."""

    def __init__(self, telegram_service=None):
        self.telegram_service = telegram_service

    def verify_token(self, token: str) -> Tuple[bool, Dict[str, Any]]:
        """
        Verify the bot token by calling Telegram API getMe.
        Returns (is_valid, info_or_error_dict).
        """
        token = (token or "").strip()
        if not token:
            return False, {"error": "Bot token cannot be empty"}

        if self.telegram_service:
            res = self.telegram_service.get_me(token=token)
        else:
            import requests
            try:
                res = requests.get(f"https://api.telegram.org/bot{token}/getMe", timeout=10).json()
            except Exception as e:
                return False, {"error": f"Failed to connect to Telegram API: {e}"}

        if res.get("ok"):
            result = res.get("result", {})
            return True, {
                "id": result.get("id"),
                "bot_username": result.get("username", ""),
                "bot_name": result.get("first_name", ""),
                "can_join_groups": result.get("can_join_groups"),
                "can_read_all_group_messages": result.get("can_read_all_group_messages"),
                "supports_inline_queries": result.get("supports_inline_queries"),
            }
        else:
            return False, {"error": res.get("description") or res.get("error") or "Invalid Telegram Bot Token"}

    def list_bots(self) -> List[BotAccount]:
        """Return all registered bot configurations."""
        return BotAccount.query.order_by(BotAccount.is_active.desc(), BotAccount.created_at.asc()).all()

    def get_bot(self, bot_id: int) -> Optional[BotAccount]:
        """Fetch a single BotAccount by ID."""
        return db.session.get(BotAccount, bot_id)

    def get_active_bot(self) -> Optional[BotAccount]:
        """Return the currently active BotAccount."""
        return BotAccount.get_active()

    def create_bot(
        self,
        name: str,
        bot_token: str,
        is_active: bool = False,
        verify: bool = True,
    ) -> Tuple[bool, Any]:
        """
        Create a new BotAccount record.
        If verify is True, validates against Telegram getMe first.
        """
        name = (name or "").strip()
        bot_token = (bot_token or "").strip()

        if not name:
            return False, "Bot name/label is required"
        if not bot_token:
            return False, "Bot token is required"

        existing = BotAccount.query.filter_by(bot_token=bot_token).first()
        if existing:
            return False, f"A bot with this token already exists: '{existing.name}' (@{existing.bot_username})"

        bot_username = ""
        bot_display_name = name

        if verify:
            valid, info = self.verify_token(bot_token)
            if not valid:
                return False, f"Telegram validation failed: {info.get('error', 'Invalid token')}"
            bot_username = info.get("bot_username", "")
            bot_display_name = info.get("bot_name") or name

        # If no bot is currently active, force this new one to be active
        if not BotAccount.get_active():
            is_active = True

        new_bot = BotAccount(
            name=name,
            bot_token=bot_token,
            bot_username=bot_username,
            bot_name=bot_display_name,
            is_active=False,  # Set by activate if is_active
        )
        db.session.add(new_bot)
        db.session.commit()

        if is_active:
            self.activate_bot(new_bot.id)

        logger.info(f"Bot '{new_bot.name}' (@{new_bot.bot_username}) created successfully (id={new_bot.id}).")
        return True, new_bot

    def update_bot(
        self,
        bot_id: int,
        name: Optional[str] = None,
        bot_token: Optional[str] = None,
        verify: bool = True,
    ) -> Tuple[bool, Any]:
        """Update a BotAccount. Re-verifies token if updated."""
        bot = self.get_bot(bot_id)
        if not bot:
            return False, "Bot not found"

        if name is not None:
            name = name.strip()
            if name:
                bot.name = name

        if bot_token is not None:
            bot_token = bot_token.strip()
            if bot_token and bot_token != bot.bot_token:
                # Check uniqueness
                duplicate = BotAccount.query.filter(BotAccount.bot_token == bot_token, BotAccount.id != bot_id).first()
                if duplicate:
                    return False, f"Token already in use by bot '{duplicate.name}'"

                if verify:
                    valid, info = self.verify_token(bot_token)
                    if not valid:
                        return False, f"Telegram validation failed: {info.get('error', 'Invalid token')}"
                    bot.bot_username = info.get("bot_username", "")
                    if info.get("bot_name"):
                        bot.bot_name = info.get("bot_name")

                bot.bot_token = bot_token

                # If this bot is active, also swap live service token
                if bot.is_active and self.telegram_service:
                    self.telegram_service.set_token(bot.bot_token)

        bot.updated_at = utc_now()
        db.session.commit()
        return True, bot

    def activate_bot(self, bot_id: int) -> Tuple[bool, Any]:
        """
        Activate a bot by ID and deactivate all other bots.
        Dynamically updates the live TelegramService token in memory.
        """
        target = self.get_bot(bot_id)
        if not target:
            return False, "Bot not found"

        # Verify token before activating (bypassed in automated tests without network)
        from flask import current_app
        verify = True
        try:
            if current_app and current_app.config.get("TESTING") and not current_app.config.get("VERIFY_BOT_TOKEN_IN_TESTS", False):
                verify = False
        except Exception:
            pass

        if verify:
            valid, info = self.verify_token(target.bot_token)
            if not valid:
                return False, f"Cannot activate bot: Telegram token check failed ({info.get('error')})"

            # Cache refreshed info
            if info.get("bot_username"):
                target.bot_username = info["bot_username"]
            if info.get("bot_name"):
                target.bot_name = info["bot_name"]

        # Atomically activate target and deactivate all others
        activated = BotAccount.activate(bot_id)

        # Dynamically swap token in running TelegramService
        if self.telegram_service:
            self.telegram_service.set_token(target.bot_token)

        logger.info(f"Bot #{target.id} '{target.name}' (@{target.bot_username}) is now the ACTIVE bot.")
        return True, activated

    def delete_bot(self, bot_id: int) -> Tuple[bool, Any]:
        """
        Delete a BotAccount.
        If target is active and other bots exist, automatically switches active to the next bot.
        If it is the only bot, deletes it and unsets the active token so the user can reconfigure.
        """
        target = self.get_bot(bot_id)
        if not target:
            return False, "Bot not found"

        # If deleting the active bot, switch to next available bot or clear token
        if target.is_active:
            next_bot = BotAccount.query.filter(BotAccount.id != bot_id).order_by(BotAccount.id.asc()).first()
            if next_bot:
                self.activate_bot(next_bot.id)
            elif self.telegram_service:
                self.telegram_service.set_token("")

        bot_name = target.name
        db.session.delete(target)
        db.session.commit()
        logger.info(f"Bot #{bot_id} '{bot_name}' deleted successfully.")
        return True, f"Bot '{bot_name}' deleted successfully."
