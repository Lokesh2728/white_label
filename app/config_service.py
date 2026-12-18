import copy
import json
import logging
import threading
from contextlib import contextmanager
from typing import Any, Dict, List, Optional
from flask import has_app_context
from flask_sqlalchemy import SQLAlchemy
from app.models import BotSetting, MenuButton

logger = logging.getLogger(__name__)


class DBConfigService:
    """High-performance, database-backed bot config service with in-memory RAM caching."""

    def __init__(
        self,
        db: SQLAlchemy,
        app=None,
        default_support_username: str = "",
        default_bot_name: str = "User Information Bot",
        default_bot_username: str = "",
    ):
        self.db = db
        self.app = app
        self.default_support_username = default_support_username.strip().lstrip("@")
        self.default_bot_name = default_bot_name.strip()
        self.default_bot_username = default_bot_username.strip().lstrip("@")
        self._lock = threading.RLock()
        self._cache: Dict[str, Any] = self._build_default_config()

    @contextmanager
    def _ctx(self):
        """Ensure an active Flask application context for database operations."""
        if has_app_context():
            yield
        elif self.app:
            with self.app.app_context():
                yield
        else:
            yield

    def _build_default_config(self) -> Dict[str, Any]:
        support_user = self.default_support_username or "support"
        bot_name = self.default_bot_name or "Bot"
        return {
            "support_username": support_user,
            "bot_username": self.default_bot_username,
            "bot_name": bot_name,
            "messages": {
                "welcome": f"Welcome to <b>{bot_name}</b>! 👋\n\nHello, <b>{{first_name}}</b>! Please select what you'd like to do using the buttons below:",
                "welcome_image": "",
                "help": f"❓ <b>{bot_name} Help:</b>\n\n• <b>👤 My Profile:</b> View your captured Telegram record.\n• <b>💬 1-on-1 Chat:</b> Open a direct private 1-on-1 chat with support.\n\nTap any button below to get started.",
                "chat_prompt": f"💬 <b>Start 1-on-1 Chat</b>\n\nTap the button below to start a private 1-on-1 chat directly with <b>@{support_user}</b>:",
            },
            "menu_buttons": [
                {"id": "btn_profile", "text": "👤 My Profile", "type": "action", "value": "profile", "row": 0, "enabled": True, "sort_order": 0},
                {"id": "btn_chat", "text": "💬 1-on-1 Chat", "type": "action", "value": "chat", "row": 0, "enabled": True, "sort_order": 1},
                {"id": "btn_help", "text": "❓ Help", "type": "action", "value": "help", "row": 1, "enabled": True, "sort_order": 2},
            ],
            "bot_commands": [
                {"command": "start", "description": "Welcome & show menu", "action": "start", "value": "", "enabled": True},
                {"command": "chat", "description": "Start 1-on-1 private chat with support", "action": "chat", "value": "", "enabled": True},
            ],
            "questions": {},
        }

    def load_cache_and_seed(self) -> None:
        """Seed default configuration into database if empty, and warm up RAM cache."""
        with self._ctx():
            with self._lock:
                try:
                    # 1. Check if settings exist; seed defaults if empty
                    settings_count = BotSetting.query.count()
                    defaults = self._build_default_config()

                    if settings_count == 0:
                        logger.info("Initializing database with default bot settings...")
                        settings_to_add = [
                            BotSetting(key="support_username", value=defaults["support_username"]),
                            BotSetting(key="bot_username", value=defaults["bot_username"]),
                            BotSetting(key="bot_name", value=defaults["bot_name"]),
                            BotSetting(key="messages", value=json.dumps(defaults["messages"])),
                            BotSetting(key="questions", value=json.dumps(defaults["questions"])),
                            BotSetting(key="bot_commands", value=json.dumps(defaults["bot_commands"])),
                        ]
                        for s in settings_to_add:
                            self.db.session.add(s)
                    else:
                        # Ensure bot_commands key exists for existing databases
                        cmd_setting = self.db.session.get(BotSetting, "bot_commands")
                        if not cmd_setting:
                            self.db.session.add(BotSetting(key="bot_commands", value=json.dumps(defaults["bot_commands"])))

                    # Ensure menu_buttons has image_url and parent_id columns
                    try:
                        with self.db.engine.connect() as conn:
                            conn.execute(self.db.text("ALTER TABLE menu_buttons ADD COLUMN image_url TEXT"))
                            conn.commit()
                    except Exception:
                        pass
                    try:
                        with self.db.engine.connect() as conn:
                            conn.execute(self.db.text("ALTER TABLE menu_buttons ADD COLUMN parent_id VARCHAR(64)"))
                            conn.commit()
                    except Exception:
                        pass

                    # 2. Check if menu buttons exist; seed defaults if empty
                    buttons_count = MenuButton.query.count()
                    if buttons_count == 0:
                        logger.info("Initializing database with default menu buttons...")
                        for b in defaults["menu_buttons"]:
                            mb = MenuButton(
                                id=b["id"],
                                text=b["text"],
                                type=b.get("type", "action"),
                                value=b["value"],
                                row=b.get("row", 0),
                                enabled=b.get("enabled", True),
                                sort_order=b.get("sort_order", 0),
                                image_url=b.get("image_url", ""),
                            )
                            self.db.session.add(mb)

                    self.db.session.commit()

                    # 3. Populate RAM cache directly from database
                    self._refresh_cache_from_db()
                except Exception as e:
                    logger.error(f"Error initializing / loading config cache: {e}")
                    self.db.session.rollback()

    def _refresh_cache_from_db(self) -> None:
        """Read database records and populate the in-memory RAM cache."""
        defaults = self._build_default_config()
        settings = {s.key: s.value for s in BotSetting.query.all()}

        support_username = settings.get("support_username") or defaults["support_username"]
        bot_username = settings.get("bot_username") or defaults["bot_username"]
        bot_name = settings.get("bot_name") or defaults["bot_name"]

        # Parse messages
        messages = copy.deepcopy(defaults["messages"])
        if "messages" in settings:
            try:
                parsed_msgs = json.loads(settings["messages"])
                if isinstance(parsed_msgs, dict):
                    messages.update(parsed_msgs)
            except Exception:
                pass

        # Parse questions
        questions = copy.deepcopy(defaults["questions"])
        if "questions" in settings:
            try:
                parsed_q = json.loads(settings["questions"])
                if isinstance(parsed_q, dict):
                    questions = parsed_q
            except Exception:
                pass

        # Parse bot commands
        bot_commands = copy.deepcopy(defaults.get("bot_commands", []))
        if "bot_commands" in settings:
            try:
                parsed_cmds = json.loads(settings["bot_commands"])
                if isinstance(parsed_cmds, list):
                    bot_commands = parsed_cmds
            except Exception:
                pass

        # Fetch menu buttons
        buttons_query = MenuButton.query.order_by(MenuButton.row.asc(), MenuButton.sort_order.asc(), MenuButton.id.asc()).all()
        menu_buttons = [b.to_dict() for b in buttons_query] if buttons_query else defaults["menu_buttons"]

        self._cache = {
            "support_username": support_username,
            "bot_username": bot_username,
            "bot_name": bot_name,
            "messages": messages,
            "questions": questions,
            "menu_buttons": menu_buttons,
            "bot_commands": bot_commands,
        }

    # -------------------------------------------------------------
    # High-Speed Cached Accessors (Microsecond Lookups from RAM)
    # -------------------------------------------------------------
    def get_config(self) -> Dict[str, Any]:
        """Fetch current configuration directly from RAM cache."""
        with self._lock:
            return copy.deepcopy(self._cache)

    def get_messages(self) -> Dict[str, str]:
        """Fetch messages map from RAM cache."""
        with self._lock:
            return copy.deepcopy(self._cache.get("messages", {}))

    def get_questions(self) -> Dict[str, str]:
        """Fetch dynamic questions from RAM cache."""
        with self._lock:
            return copy.deepcopy(self._cache.get("questions", {}))

    def get_support_username(self) -> str:
        """Fetch support username from RAM cache."""
        with self._lock:
            return (self._cache.get("support_username") or self.default_support_username).lstrip("@")

    def get_enabled_buttons(self) -> List[Dict[str, Any]]:
        """Fetch all enabled buttons from RAM cache."""
        with self._lock:
            buttons = self._cache.get("menu_buttons", [])
            return [copy.deepcopy(b) for b in buttons if b.get("enabled", True)]

    def get_main_menu_buttons(self) -> List[Dict[str, Any]]:
        """Fetch enabled top-level buttons (parent_id is empty/None) for the main menu."""
        with self._lock:
            buttons = self._cache.get("menu_buttons", [])
            return [
                copy.deepcopy(b)
                for b in buttons
                if b.get("enabled", True) and not str(b.get("parent_id") or "").strip()
            ]

    def get_child_buttons(self, parent_id: str) -> List[Dict[str, Any]]:
        """Fetch enabled child buttons belonging to a specific parent submenu."""
        with self._lock:
            clean_pid = str(parent_id or "").strip()
            buttons = self._cache.get("menu_buttons", [])
            return [
                copy.deepcopy(b)
                for b in buttons
                if b.get("enabled", True) and str(b.get("parent_id") or "").strip() == clean_pid
            ]

    def get_bot_commands(self) -> List[Dict[str, Any]]:
        """Fetch all configured bot commands from RAM cache."""
        with self._lock:
            return copy.deepcopy(self._cache.get("bot_commands", []))

    def get_enabled_commands(self) -> List[Dict[str, Any]]:
        """Fetch only enabled bot commands from RAM cache."""
        with self._lock:
            return [copy.deepcopy(c) for c in self._cache.get("bot_commands", []) if c.get("enabled", True)]

    def get_button_by_id(self, button_id: str) -> Optional[Dict[str, Any]]:
        """Instant lookup for a button by ID from RAM cache."""
        with self._lock:
            for b in self._cache.get("menu_buttons", []):
                if b.get("id") == button_id:
                    return copy.deepcopy(b)
            return None

    # -------------------------------------------------------------
    # Persistence & Cache Invalidation
    # -------------------------------------------------------------
    def update_config(self, new_config: Dict[str, Any]) -> Dict[str, Any]:
        """Persist configuration updates to MySQL and instantly flush to RAM cache."""
        with self._ctx():
            with self._lock:
                if not isinstance(new_config, dict):
                    raise ValueError("Config must be a JSON object")

                # 1. Update BotSettings
                if "support_username" in new_config:
                    val = str(new_config["support_username"]).strip().lstrip("@")
                    s = self.db.session.get(BotSetting, "support_username")
                    if not s:
                        self.db.session.add(BotSetting(key="support_username", value=val))
                    else:
                        s.value = val

                if "bot_username" in new_config:
                    val = str(new_config["bot_username"]).strip().lstrip("@")
                    s = self.db.session.get(BotSetting, "bot_username")
                    if not s:
                        self.db.session.add(BotSetting(key="bot_username", value=val))
                    else:
                        s.value = val

                if "bot_name" in new_config:
                    val = str(new_config["bot_name"]).strip()
                    s = self.db.session.get(BotSetting, "bot_name")
                    if not s:
                        self.db.session.add(BotSetting(key="bot_name", value=val))
                    else:
                        s.value = val

                if "messages" in new_config and isinstance(new_config["messages"], dict):
                    val = json.dumps(new_config["messages"], ensure_ascii=False)
                    s = self.db.session.get(BotSetting, "messages")
                    if not s:
                        self.db.session.add(BotSetting(key="messages", value=val))
                    else:
                        s.value = val

                if "questions" in new_config and isinstance(new_config["questions"], dict):
                    val = json.dumps(new_config["questions"], ensure_ascii=False)
                    s = self.db.session.get(BotSetting, "questions")
                    if not s:
                        self.db.session.add(BotSetting(key="questions", value=val))
                    else:
                        s.value = val

                if "bot_commands" in new_config and isinstance(new_config["bot_commands"], list):
                    clean_cmds = []
                    for c in new_config["bot_commands"]:
                        if not isinstance(c, dict):
                            continue
                        cmd_name = str(c.get("command", "")).strip().lstrip("/").lower()
                        cmd_name = "".join(ch for ch in cmd_name if ch.isalnum() or ch == "_")[:32]
                        if not cmd_name:
                            continue
                        clean_cmds.append({
                            "command": cmd_name,
                            "description": str(c.get("description") or "Bot command").strip()[:256],
                            "action": str(c.get("action") or "start").strip().lower(),
                            "value": str(c.get("value") or "").strip(),
                            "enabled": bool(c.get("enabled", True)),
                        })
                    val = json.dumps(clean_cmds, ensure_ascii=False)
                    s = self.db.session.get(BotSetting, "bot_commands")
                    if not s:
                        self.db.session.add(BotSetting(key="bot_commands", value=val))
                    else:
                        s.value = val

                # 2. Update Menu Buttons
                if "menu_buttons" in new_config and isinstance(new_config["menu_buttons"], list):
                    incoming_buttons = new_config["menu_buttons"]
                    incoming_ids = set()

                    for idx, b in enumerate(incoming_buttons):
                        b_id = str(b.get("id") or f"btn_{idx}").strip()
                        incoming_ids.add(b_id)
                        mb = self.db.session.get(MenuButton, b_id)
                        img_val = str(b.get("image_url") or "").strip()
                        parent_val = str(b.get("parent_id") or "").strip() or None
                        if not mb:
                            mb = MenuButton(
                                id=b_id,
                                text=b.get("text", "Button"),
                                type=b.get("type", "action"),
                                value=b.get("value", ""),
                                row=int(b.get("row", 0)),
                                enabled=bool(b.get("enabled", True)),
                                sort_order=idx,
                                image_url=img_val,
                                parent_id=parent_val,
                            )
                            self.db.session.add(mb)
                        else:
                            mb.text = b.get("text", mb.text)
                            mb.type = b.get("type", mb.type)
                            mb.value = b.get("value", mb.value)
                            mb.row = int(b.get("row", mb.row))
                            mb.enabled = bool(b.get("enabled", mb.enabled))
                            mb.sort_order = idx
                            mb.image_url = img_val
                            mb.parent_id = parent_val

                    all_existing = MenuButton.query.all()
                    for existing in all_existing:
                        if existing.id not in incoming_ids:
                            self.db.session.delete(existing)

                self.db.session.commit()

                # 3. Immediately refresh RAM cache
                self._refresh_cache_from_db()
                return copy.deepcopy(self._cache)


# Backward compatibility alias
ConfigService = DBConfigService
