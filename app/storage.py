import json
import logging
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Set
from flask import has_app_context
from flask_sqlalchemy import SQLAlchemy
from app.models import ProcessedUpdate, User, utc_now

logger = logging.getLogger(__name__)


class SQLStorage:
    """Thread-safe, high-performance database storage layer for users and update tracking."""

    def __init__(self, db: SQLAlchemy, app=None):
        self.db = db
        self.app = app
        self._lock = threading.RLock()
        self._processed_cache: Set[int] = set()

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

    def warm_cache(self) -> None:
        """Warm up in-memory cache with recent update IDs for microsecond deduplication."""
        try:
            with self._ctx():
                with self._lock:
                    records = ProcessedUpdate.query.order_by(ProcessedUpdate.update_id.desc()).limit(10000).all()
                    self._processed_cache = {r.update_id for r in records}
        except Exception:
            pass

    # -------------------------------------------------------------
    # User Profile Operations
    # -------------------------------------------------------------
    def get_user(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve a user record by Telegram ID."""
        with self._ctx():
            with self._lock:
                user = self.db.session.get(User, int(telegram_id))
                return user.to_dict() if user else None

    def get_all_users(self) -> Dict[str, Any]:
        """Return a dictionary of all user records mapped by string telegram_id."""
        with self._ctx():
            with self._lock:
                users = User.query.all()
                return {str(u.telegram_id): u.to_dict() for u in users}

    def upsert_user_interaction(self, user_info: Dict[str, Any], chat_id: int) -> Dict[str, Any]:
        """Automatically capture or update user metadata whenever they interact."""
        with self._ctx():
            with self._lock:
                tg_id = int(user_info["id"])
                user = self.db.session.get(User, tg_id)
                now = utc_now()

                if not user:
                    user = User(
                        telegram_id=tg_id,
                        chat_id=chat_id,
                        username=user_info.get("username"),
                        first_name=user_info.get("first_name", "") or "",
                        last_name=user_info.get("last_name"),
                        language_code=user_info.get("language_code"),
                        created_at=now,
                        updated_at=now,
                    )
                    self.db.session.add(user)
                else:
                    user.chat_id = chat_id
                    if "username" in user_info:
                        user.username = user_info.get("username")
                    if "first_name" in user_info:
                        user.first_name = user_info.get("first_name", "") or ""
                    if "last_name" in user_info:
                        user.last_name = user_info.get("last_name")
                    if "language_code" in user_info:
                        user.language_code = user_info.get("language_code")
                    user.updated_at = now

                self.db.session.commit()
                return user.to_dict()

    def update_user_fields(self, telegram_id: int, **fields: Any) -> Optional[Dict[str, Any]]:
        """Update specific fields for a user (e.g. step, full_name, email, etc.)."""
        with self._ctx():
            with self._lock:
                user = self.db.session.get(User, int(telegram_id))
                if not user:
                    return None

                known_columns = {
                    "chat_id",
                    "username",
                    "first_name",
                    "last_name",
                    "full_name",
                    "language_code",
                    "step",
                }
                extra: Dict[str, Any] = {}
                if user.extra_data:
                    try:
                        extra = json.loads(user.extra_data)
                    except Exception:
                        extra = {}

                for key, val in fields.items():
                    if key in known_columns:
                        setattr(user, key, val)
                    else:
                        extra[key] = val

                user.extra_data = json.dumps(extra)
                user.updated_at = utc_now()
                self.db.session.commit()
                return user.to_dict()

    def delete_user(self, telegram_id: int) -> bool:
        """Delete a user record by Telegram ID."""
        with self._ctx():
            with self._lock:
                user = self.db.session.get(User, int(telegram_id))
                if user:
                    self.db.session.delete(user)
                    self.db.session.commit()
                    return True
                return False

    def save_all_users(self, users: Dict[str, Any]) -> None:
        """Bulk overwrite/upsert user records (used for direct web JSON editor / imports)."""
        with self._ctx():
            with self._lock:
                now = utc_now()
                for tg_id_str, udata in users.items():
                    try:
                        tg_id = int(udata.get("telegram_id") or tg_id_str)
                    except (ValueError, TypeError):
                        continue

                    user = self.db.session.get(User, tg_id)
                    chat_id = udata.get("chat_id") or tg_id
                    first_name = udata.get("first_name", "") or ""
                    last_name = udata.get("last_name")
                    username = udata.get("username")
                    full_name = udata.get("full_name")
                    step = udata.get("step", 0)
                    lang = udata.get("language_code")

                    standard_keys = {
                        "telegram_id", "chat_id", "first_name", "last_name",
                        "username", "full_name", "step", "language_code",
                        "created_at", "updated_at", "extra_data"
                    }
                    extra = {k: v for k, v in udata.items() if k not in standard_keys}

                    if not user:
                        user = User(
                            telegram_id=tg_id,
                            chat_id=chat_id,
                            username=username,
                            first_name=first_name,
                            last_name=last_name,
                            full_name=full_name,
                            step=step,
                            language_code=lang,
                            extra_data=json.dumps(extra),
                            created_at=now,
                            updated_at=now,
                        )
                        self.db.session.add(user)
                    else:
                        user.chat_id = chat_id
                        user.username = username
                        user.first_name = first_name
                        user.last_name = last_name
                        if full_name:
                            user.full_name = full_name
                        user.step = step
                        user.language_code = lang
                        user.extra_data = json.dumps(extra)
                        user.updated_at = now

                self.db.session.commit()

    # -------------------------------------------------------------
    # Processed Updates (Deduplication)
    # -------------------------------------------------------------
    def is_update_processed(self, update_id: int) -> bool:
        """Check whether an incoming update_id was already handled (microsecond in-memory lookup)."""
        with self._lock:
            if update_id in self._processed_cache:
                return True

        with self._ctx():
            with self._lock:
                exists = self.db.session.get(ProcessedUpdate, update_id) is not None
                if exists:
                    self._processed_cache.add(update_id)
                return exists

    def mark_update_processed(self, update_id: int) -> None:
        """Record an update_id to guarantee idempotent processing."""
        with self._lock:
            self._processed_cache.add(update_id)
            if len(self._processed_cache) > 15000:
                self._processed_cache = set(list(self._processed_cache)[-10000:])

        with self._ctx():
            with self._lock:
                existing = self.db.session.get(ProcessedUpdate, update_id)
                if not existing:
                    record = ProcessedUpdate(update_id=update_id, processed_at=utc_now())
                    self.db.session.add(record)
                    try:
                        self.db.session.commit()
                    except Exception:
                        self.db.session.rollback()

    def clear(self) -> None:
        """Reset storage for testing."""
        with self._ctx():
            with self._lock:
                self._processed_cache.clear()
                User.query.delete()
                ProcessedUpdate.query.delete()
                self.db.session.commit()


# Backward compatibility alias
JSONStorage = SQLStorage
