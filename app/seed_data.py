import logging
from app.models import BotConfigSetting, CampaignMessage, MenuButton, db

logger = logging.getLogger(__name__)

DEFAULT_BOT_DESCRIPTION = ""
DEFAULT_BOT_SHORT_DESCRIPTION = ""

DEFAULT_SETTINGS = {
    "support_telegram_username": "Loki2714",
    "telegram_bot_name": "White Label Trading Bot",
    "admin_telegram_chat_id": "",
    "telegram_bot_description": DEFAULT_BOT_DESCRIPTION,
    "telegram_bot_short_description": DEFAULT_BOT_SHORT_DESCRIPTION,
}

MESSAGE_1_TEXT = (
    "🚀 <b>Welcome to Your White Label Trading Platform!</b>\n\n"
    "Launch your own branded trading business with a ready-to-use platform.\n"
    "Choose the platform that best fits your business. Both options include <b>UNLIMITED IDs with ZERO per-ID charges</b>.\n\n"
    "━━━━━━━━━━━━━━\n"
    "🔹 <b>PLATFORM 01 — Trading UI</b>\n"
    "🔗 <b>User Panel Demo:</b> https://demo2-d.netlify.app\n"
    "🔐 <b>Admin Panel:</b> https://admin2.profitmaxx.co.in/login\n"
    "👤 <b>Login ID:</b> <code>ADM001</code>\n"
    "🔑 <b>Password:</b> <code>11223355</code>\n\n"
    "━━━━━━━━━━━━━━\n"
    "🔹 <b>PLATFORM 02 — Advanced Trading UI</b>\n"
    "🔗 <b>Live Demo:</b> https://demo.profitmaxx.co.in/market\n"
    "🔐 <b>Admin Panel:</b> https://admin2.profitmaxx.co.in/login\n"
    "👤 <b>Login ID:</b> <code>ADM001</code>\n"
    "🔑 <b>Password:</b> <code>11223355</code>\n\n"
    "━━━━━━━━━━━━━━\n"
    "✨ <b>Platform Highlights</b>\n"
    "✅ Your Own Brand, Logo & Domain\n"
    "✅ Professional Trading Interface\n"
    "✅ Unlimited User IDs\n"
    "✅ No Per-ID Charges\n"
    "✅ Modern & Smooth Trading Experience\n"
    "✅ Dedicated Admin Panel\n\n"
    "💼 <i>Your Brand. Your Platform. Your Business.</i>\n"
    "📞 <b>Interested?</b> Contact us for pricing, setup details or a personal live walkthrough."
)

MESSAGE_2_TEXT = (
    "💰 <b>Affordable Pricing Plans</b>\n\n"
    "Choose the plan that works best for your business:\n\n"
    "🔹 <b>Monthly Plan</b>\n"
    "₹35,000 / Month\n\n"
    "🔹 <b>One-Time Plan</b>\n"
    "₹1,00,000 for 9 Months\n\n"
    "🏢 <b>Hosted on Your Own Server</b>\n\n"
    "🚀 <b>Want to get started or have questions about pricing and setup?</b>\n"
    "📩 Contact us for enquiries, details and a personal walkthrough: @{support_username}"
)

DEFAULT_CAMPAIGN_MESSAGES = [
    {
        "step_number": 1,
        "title": "Message 1 — White Label Platforms Overview (Immediate)",
        "delay_minutes": 0,
        "delay_seconds": 0,
        "media_type": "none",
        "media_urls": "",
        "message_text": MESSAGE_1_TEXT,
        "is_active": True,
        "sort_order": 1,
    },
    {
        "step_number": 2,
        "title": "Message 2 — Affordable Pricing Plans (After 2 minutes)",
        "delay_minutes": 2,
        "delay_seconds": 0,
        "media_type": "none",
        "media_urls": "",
        "message_text": MESSAGE_2_TEXT,
        "is_active": True,
        "sort_order": 2,
    },
]

DEFAULT_MENU_BUTTONS = [
    {
        "id": "btn_pricing",
        "text": "💰 Pricing Plans",
        "type": "reply_text",
        "value": MESSAGE_2_TEXT,
        "is_single_use": True,
        "placement": "inline_message",
        "row": 0,
        "enabled": True,
        "sort_order": 1,
    },
    {
        "id": "btn_contact",
        "text": "📞 Connect With Team",
        "type": "url",
        "url": "https://t.me/{support_username}?text=Hi%2C%20I%27ve%20gone%20through%20the%20demos%20and%20pricing%2C%20and%20I%27m%20quite%20interested%20in%20the%20platform.%20I%27d%20like%20to%20know%20how%20to%20get%20started.%20Could%20you%20guide%20me%20through%20the%20next%20steps%3F",
        "value": (
            "📞 <b>Connect With Team & Personal Walkthrough:</b>\n\n"
            "Interested in launching your own branded platform or have questions about setup?\n\n"
            "👉 Chat directly with our support team: @{support_username}\n"
            "🔗 Direct link: https://t.me/{support_username}?text=Hi%2C%20I%27ve%20gone%20through%20the%20demos%20and%20pricing%2C%20and%20I%27m%20quite%20interested%20in%20the%20platform.%20I%27d%20like%20to%20know%20how%20to%20get%20started.%20Could%20you%20guide%20me%20through%20the%20next%20steps%3F"
        ),
        "placement": "inline_message",
        "row": 1,
        "enabled": True,
        "sort_order": 2,
    },
]


def seed_default_campaign_and_settings() -> None:
    """Initialize database with default settings, messages, and dynamic menu buttons."""
    try:
        # 1. Seed global config settings
        for key, default_val in DEFAULT_SETTINGS.items():
            setting = db.session.get(BotConfigSetting, key)
            if not setting:
                db.session.add(BotConfigSetting(key=key, value=default_val))

        # 2. Seed campaign messages if empty or update default 2 messages
        for msg_data in DEFAULT_CAMPAIGN_MESSAGES:
            existing_msg = CampaignMessage.query.filter_by(step_number=msg_data["step_number"]).first()
            if not existing_msg:
                db.session.add(CampaignMessage(**msg_data))
            else:
                existing_msg.title = msg_data["title"]
                existing_msg.message_text = msg_data["message_text"]

        # 3. Seed menu buttons & ensure all are inline_message
        for btn in DEFAULT_MENU_BUTTONS:
            existing_btn = db.session.get(MenuButton, btn["id"])
            if not existing_btn:
                mb = MenuButton(
                    id=btn["id"],
                    text=btn["text"],
                    type=btn.get("type", "reply_text"),
                    value=btn["value"],
                    url=btn.get("url", ""),
                    placement=btn.get("placement", "inline_message"),
                    row=btn.get("row", 0),
                    enabled=btn.get("enabled", True),
                    sort_order=btn.get("sort_order", 0),
                    is_single_use=btn.get("is_single_use", False),
                )
                db.session.add(mb)
            else:
                existing_btn.placement = "inline_message"
                existing_btn.text = btn["text"]
                existing_btn.url = btn.get("url", "")
                existing_btn.value = btn.get("value", "")
                if "is_single_use" in btn:
                    existing_btn.is_single_use = btn["is_single_use"]

        for mb in MenuButton.query.all():
            if mb.placement != "inline_message":
                mb.placement = "inline_message"

        db.session.commit()
        logger.info("Default White Label platform settings, messages, and menu buttons verified.")
    except Exception as e:
        logger.error(f"Error seeding campaign and settings: {e}")
        db.session.rollback()


def reset_campaign_messages_to_whitelabel_flow() -> None:
    """Force reset messages and menu buttons to the clean White Label platform specification."""
    try:
        CampaignMessage.query.delete()
        MenuButton.query.delete()
        db.session.commit()

        for msg_data in DEFAULT_CAMPAIGN_MESSAGES:
            db.session.add(CampaignMessage(**msg_data))

        for btn in DEFAULT_MENU_BUTTONS:
            mb = MenuButton(
                id=btn["id"],
                text=btn["text"],
                type=btn.get("type", "reply_text"),
                value=btn["value"],
                url=btn.get("url", ""),
                placement=btn.get("placement", "inline_message"),
                row=btn.get("row", 0),
                enabled=btn.get("enabled", True),
                sort_order=btn.get("sort_order", 0),
            )
            db.session.add(mb)

        db.session.commit()
        logger.info("Successfully reset campaign messages and menu to White Label platform flow.")
    except Exception as e:
        logger.error(f"Error resetting campaign messages: {e}")
        db.session.rollback()
