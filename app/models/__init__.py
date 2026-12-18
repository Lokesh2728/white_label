"""
Models package for White Label Trading Platform Telegram Bot.
Exports all active database models and central SQLAlchemy instance.
"""

from app.models.base import db, utc_now
from app.models.admin import AdminUser
from app.models.bot_account import BotAccount
from app.models.bot_user import BotUser
from app.models.campaign import CampaignMessage, FollowupJob
from app.models.config import BotConfigSetting
from app.models.logs import BotMessageLog, ProcessedUpdate, UserEventLog
from app.models.legacy import BotSetting, MenuButton, User

__all__ = [
    "db",
    "utc_now",
    "AdminUser",
    "BotAccount",
    "BotUser",
    "CampaignMessage",
    "FollowupJob",
    "BotConfigSetting",
    "UserEventLog",
    "BotMessageLog",
    "ProcessedUpdate",
    "User",
    "BotSetting",
    "MenuButton",
]
