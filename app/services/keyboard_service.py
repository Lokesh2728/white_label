import logging
from typing import Any, Dict, List, Optional
from app.models.legacy import MenuButton

logger = logging.getLogger(__name__)


class KeyboardService:
    """Service to generate Telegram Reply Keyboards and Inline Menus."""

    @staticmethod
    def build_reply_keyboard(
        buttons: Optional[List[Dict[str, Any]]] = None,
        telegram_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Bottom reply keyboards are dismissed in favor of inline message buttons.
        Returns remove_keyboard unless explicit bottom_keyboard buttons are present.
        """
        clicked_button_ids = set()
        if telegram_id:
            try:
                from app.models import UserEventLog
                clicks = (
                    UserEventLog.query.filter_by(telegram_id=telegram_id, event_type="button_click")
                    .all()
                )
                clicked_button_ids = {c.details for c in clicks if c.details}
            except Exception as e:
                logger.warning(f"Failed to query clicked button logs: {e}")

        if buttons is None:
            try:
                db_buttons = (
                    MenuButton.query.filter_by(enabled=True, placement="bottom_keyboard")
                    .order_by(MenuButton.row.asc(), MenuButton.sort_order.asc())
                    .all()
                )
                buttons = [b.to_dict() for b in db_buttons]
            except Exception:
                buttons = []

        rows: Dict[int, List[Dict[str, Any]]] = {}
        for b in buttons:
            if not b.get("enabled", True):
                continue
            if b.get("placement") != "bottom_keyboard":
                continue

            r = int(b.get("row", 0))
            btn_text = b.get("text", "Button")
            is_disabled = bool(b.get("is_single_use")) and (b.get("id") in clicked_button_ids)
            if is_disabled:
                clean_name = btn_text.replace("▫️", "").replace("🔒", "").strip()
                rows.setdefault(r, []).append({"text": f"▫️ {clean_name}"})
            else:
                rows.setdefault(r, []).append({"text": btn_text})

        keyboard = [rows[r] for r in sorted(rows.keys()) if rows[r]]
        if keyboard:
            return {"keyboard": keyboard, "resize_keyboard": True, "is_persistent": True}

        return {"remove_keyboard": True}

    @staticmethod
    def build_inline_keyboard(
        buttons: Optional[List[Dict[str, Any]]] = None,
        telegram_id: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Build an inline keyboard attached directly to a message from active menu buttons.
        Single-use buttons already clicked by telegram_id are rendered as permanently disabled (callback_data='noop').
        """
        clicked_button_ids = set()
        if telegram_id:
            try:
                from app.models import UserEventLog
                clicks = (
                    UserEventLog.query.filter_by(telegram_id=telegram_id, event_type="button_click")
                    .all()
                )
                clicked_button_ids = {c.details for c in clicks if c.details}
            except Exception as e:
                logger.warning(f"Failed to query clicked button logs: {e}")

        if buttons is None:
            try:
                db_buttons = (
                    MenuButton.query.filter_by(enabled=True)
                    .order_by(MenuButton.row.asc(), MenuButton.sort_order.asc())
                    .all()
                )
                buttons = [b.to_dict() for b in db_buttons]
            except Exception as e:
                logger.warning(f"Failed to query MenuButtons for inline keyboard: {e}")
                buttons = []

        rows: Dict[int, List[Dict[str, Any]]] = {}
        for b in buttons:
            if not b.get("enabled", True):
                continue

            r = int(b.get("row", 0))
            if r not in rows:
                rows[r] = []

            btn_text = b.get("text", "Button")
            btn_url = (b.get("url") or "").strip()
            if "{support_username}" in btn_url:
                try:
                    from app.models import BotConfigSetting
                    from app.models.base import db
                    s = db.session.get(BotConfigSetting, "support_telegram_username")
                    sup = s.value.strip().lstrip("@") if s else "Loki2714"
                    btn_url = btn_url.replace("{support_username}", sup)
                except Exception:
                    btn_url = btn_url.replace("{support_username}", "Loki2714")

            is_single_use = bool(b.get("is_single_use"))
            is_clicked = is_single_use and (b.get("id") in clicked_button_ids)

            clean_btn_text = (
                btn_text.replace("🔒", "")
                .replace("▫️", "")
                .replace("(Disabled)", "")
                .replace("(disabled)", "")
                .strip()
            )

            if is_clicked:
                # Disabled inline button: inert, callback_data='noop' produces zero action/no response
                rows[r].append({
                    "text": f" {clean_btn_text}",
                    "callback_data": "noop",
                })
            elif is_single_use:
                # Single-use: route through callback to enable 1-click auto-disable in chat
                rows[r].append({
                    "text": clean_btn_text,
                    "callback_data": f"btn:{b.get('id')}",
                })
            elif btn_url:
                if not (btn_url.startswith("http://") or btn_url.startswith("https://") or btn_url.startswith("tg://")):
                    btn_url = f"https://{btn_url}"
                rows[r].append({
                    "text": btn_text,
                    "url": btn_url,
                })
            else:
                rows[r].append({
                    "text": btn_text,
                    "callback_data": f"btn:{b.get('id')}",
                })

        keyboard = [rows[r] for r in sorted(rows.keys()) if rows[r]]
        if not keyboard:
            try:
                from app.models import BotConfigSetting
                from app.models.base import db
                s = db.session.get(BotConfigSetting, "support_telegram_username")
                sup = s.value.strip().lstrip("@") if s else "Loki2714"
            except Exception:
                sup = "Loki2714"
            keyboard = [
                [
                    {"text": "💰 Pricing Plans", "callback_data": "btn:btn_pricing"},
                    {"text": "📞 Connect With Team ↗️", "url": f"https://t.me/{sup}?text=Hi%2C%20I%27ve%20gone%20through%20the%20demos%20and%20pricing%2C%20and%20I%27m%20quite%20interested%20in%20the%20platform.%20I%27d%20like%20to%20know%20how%20to%20get%20started.%20Could%20you%20guide%20me%20through%20the%20next%20steps%3F"},
                ],
            ]

        return {"inline_keyboard": keyboard}

    @staticmethod
    def build_inline_url_keyboard(button_text: str, url: str, is_web_app: bool = False) -> Dict[str, Any]:
        """Build an inline keyboard with a 1-click URL / WebApp redirect button."""
        clean_url = (url or "").strip()
        if is_web_app and clean_url.startswith("https://") and "t.me/" not in clean_url:
            btn = {"text": button_text, "web_app": {"url": clean_url}}
        else:
            if not (clean_url.startswith("http://") or clean_url.startswith("https://") or clean_url.startswith("tg://")):
                clean_url = f"https://{clean_url}"
            btn = {"text": button_text, "url": clean_url}
        return {"inline_keyboard": [[btn]]}

    @staticmethod
    def remove_reply_keyboard() -> Dict[str, Any]:
        """Dismiss reply keyboard if needed."""
        return {"remove_keyboard": True}
