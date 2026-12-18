"""
Telegram Bot Accounts Management package.
Provides multi-bot credentials management, single-active switching, and verification.
"""

from app.bots.routes import bots_bp
from app.bots.service import BotManagerService
from app.models.bot_account import BotAccount

__all__ = [
    "bots_bp",
    "BotManagerService",
    "BotAccount",
]
