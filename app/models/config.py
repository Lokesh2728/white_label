from app.models.base import db


class BotConfigSetting(db.Model):
    """
    Global key-value configuration editable from the admin dashboard:
      - account_registration_url
      - stated_deposit_amount (e.g. 40,000)
      - support_telegram_username
      - admin_telegram_chat_id
      - welcome_video_url_or_id
      - verified_screenshot_urls
      - quiet_hours_enabled
      - quiet_hours_start
      - quiet_hours_end
    """

    __tablename__ = "bot_config_settings"

    key = db.Column(db.String(64), primary_key=True)
    value = db.Column(db.Text, nullable=False)
