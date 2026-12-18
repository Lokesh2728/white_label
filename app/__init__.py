import csv
import html
import io
import json
import logging
import mimetypes
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Type
import requests
from flask import Flask, Response, jsonify, redirect, render_template, request, send_from_directory
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from app.bot_logic import BotLogic
from app.config import Config
from app.config_service import DBConfigService
from app.followup_service import FollowupService
from app.models import (
    AdminUser,
    BotAccount,
    BotConfigSetting,
    BotMessageLog,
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
from app.auth import auth_bp, jwt_required, superadmin_required
from app.bots import bots_bp
from app.seed_data import (
    DEFAULT_BOT_DESCRIPTION,
    DEFAULT_BOT_SHORT_DESCRIPTION,
    reset_campaign_messages_to_whitelabel_flow,
    seed_default_campaign_and_settings,
)
from app.storage import SQLStorage
from app.telegram_service import TelegramService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def create_app(config_class: Type[Config] = Config) -> Flask:
    """Flask Application Factory."""
    app = Flask(__name__, template_folder="templates")
    app.config.from_object(config_class)
    app.url_map.strict_slashes = False

    # -------------------------------------------------------------
    # Database Initialization & Resilient Fallback
    # -------------------------------------------------------------
    db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")

    def fallback_to_sqlite(reason: str):
        logger.warning(
            f"{reason}. Falling back to local SQLite database (data/bot.db) for uninterrupted operation."
        )
        Config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        bot_db_path = (Config.DATA_DIR / "bot.db").resolve().as_posix()
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{bot_db_path}"
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"connect_args": {"check_same_thread": False}}

    try:
        parsed_url = make_url(db_uri)
    except Exception as e:
        fallback_to_sqlite(f"Invalid or unparseable database URI '{db_uri}' ({e})")
        db_uri = app.config["SQLALCHEMY_DATABASE_URI"]
        parsed_url = make_url(db_uri)

    if ":memory:" in db_uri or db_uri in ("sqlite://", "sqlite:///:memory:"):
        app.config["SQLALCHEMY_DATABASE_URI"] = db_uri
    elif parsed_url.drivername.startswith("sqlite"):
        sub_path = db_uri.replace("sqlite:///", "")
        p = Path(sub_path)
        if not p.is_absolute():
            p = (Config.BASE_DIR / sub_path).resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{p.as_posix()}"
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"connect_args": {"check_same_thread": False}}
        logger.info(f"Using SQLite database: {app.config['SQLALCHEMY_DATABASE_URI']}")
    elif parsed_url.drivername.startswith("mysql"):
        try:
            test_engine = create_engine(db_uri, connect_args={"connect_timeout": 1})
            with test_engine.connect():
                pass
            test_engine.dispose()
            logger.info(f"Connected successfully to MySQL: {db_uri.split('@')[-1]}")
        except Exception as e:
            fallback_to_sqlite(f"MySQL server is not reachable ({e})")

    db.init_app(app)

    with app.app_context():
        # Auto-create all tables on startup if they don't exist
        db.create_all()
        try:
            with db.engine.connect() as conn:
                try:
                    conn.execute(db.text("ALTER TABLE bot_users ADD COLUMN notes TEXT NULL"))
                except Exception:
                    pass
                try:
                    conn.execute(db.text("ALTER TABLE menu_buttons ADD COLUMN url TEXT NULL"))
                except Exception:
                    pass
                try:
                    conn.execute(db.text("ALTER TABLE menu_buttons ADD COLUMN is_single_use BOOLEAN DEFAULT 0"))
                except Exception:
                    pass
                try:
                    conn.execute(db.text("ALTER TABLE menu_buttons ADD COLUMN placement VARCHAR(32) DEFAULT 'bottom_keyboard'"))
                except Exception:
                    pass
                conn.commit()
        except Exception:
            pass

        # Seed default White Label Platform messages, settings & dynamic menu buttons
        seed_default_campaign_and_settings()

        # Seed default superadmin if no admin exists
        try:
            if not AdminUser.query.first():
                default_admin_username = app.config.get("DEFAULT_SUPERADMIN_USERNAME", "admin")
                default_admin_password = app.config.get("DEFAULT_SUPERADMIN_PASSWORD", "Admin@12345")
                superadmin = AdminUser(
                    username=default_admin_username,
                    role="superadmin",
                    is_active=True,
                )
                superadmin.set_password(default_admin_password)
                db.session.add(superadmin)
                db.session.commit()
                logger.info(f"Default superadmin seeded: username='{default_admin_username}'")
        except Exception as e:
            logger.warning(f"Superadmin seeding check: {e}")

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(bots_bp)

    # Initialize Services
    storage = SQLStorage(db, app=app)
    config_service = DBConfigService(
        db,
        app=app,
        default_support_username=app.config.get("SUPPORT_TELEGRAM_USERNAME", "Loki2714"),
        default_bot_name=app.config.get("TELEGRAM_BOT_NAME", "White Label Trading Bot"),
        default_bot_username=app.config.get("TELEGRAM_BOT_USERNAME", ""),
    )

    with app.app_context():
        # Seed default BotAccount from .env if none exists
        try:
            env_token = app.config.get("TELEGRAM_BOT_TOKEN", "").strip()
            if not BotAccount.query.first() and env_token:
                default_bot = BotAccount(
                    name=app.config.get("TELEGRAM_BOT_NAME") or "Default Bot",
                    bot_token=env_token,
                    bot_username=app.config.get("TELEGRAM_BOT_USERNAME", ""),
                    bot_name=app.config.get("TELEGRAM_BOT_NAME", "White Label Trading Bot"),
                    is_active=True,
                )
                db.session.add(default_bot)
                db.session.commit()
                logger.info(f"Default BotAccount seeded from .env: @{default_bot.bot_username}")
        except Exception as e:
            logger.warning(f"BotAccount initial seed check: {e}")

        config_service.load_cache_and_seed()
        storage.warm_cache()

    # Determine active bot token: DB active BotAccount takes precedence over .env
    active_token = app.config.get("TELEGRAM_BOT_TOKEN", "")
    with app.app_context():
        try:
            active_bot = BotAccount.get_active()
            if active_bot and active_bot.bot_token:
                active_token = active_bot.bot_token
        except Exception:
            pass

    telegram_service = TelegramService(active_token)
    followup_service = FollowupService(telegram_service, app=app)

    bot_logic = BotLogic(
        telegram_service=telegram_service,
        followup_service=followup_service,
        storage=storage,
        config_service=config_service,
        support_username=app.config.get("SUPPORT_TELEGRAM_USERNAME", "Loki2714"),
        bot_username=app.config.get("TELEGRAM_BOT_USERNAME", ""),
        bot_name=app.config.get("TELEGRAM_BOT_NAME", "White Label Trading Bot"),
    )

    # Attach references to app object
    app.db = db  # type: ignore[attr-defined]
    app.storage = storage  # type: ignore[attr-defined]
    app.config_service = config_service  # type: ignore[attr-defined]
    app.telegram_service = telegram_service  # type: ignore[attr-defined]
    app.followup_service = followup_service  # type: ignore[attr-defined]
    app.bot_logic = bot_logic  # type: ignore[attr-defined]

    @app.before_request
    def handle_cors_preflight():
        if request.method == "OPTIONS":
            response = Response()
            origin = request.headers.get("Origin", "*")
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, PATCH, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With, Accept"
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Max-Age"] = "86400"
            return response

    @app.after_request
    def add_cors_and_security_headers(response):
        origin = request.headers.get("Origin", "*")
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, PATCH, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With, Accept"
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    # -------------------------------------------------------------
    # Web Dashboard View
    # -------------------------------------------------------------
    @app.route("/", methods=["GET"])
    @app.route("/dashboard", methods=["GET"])
    def dashboard():
        return jsonify({"ok": False, "error": "Dashboard UI disabled; API-only mode"}), 404

    @app.route("/favicon.ico", methods=["GET"])
    def favicon():
        return "", 204

    @app.route("/.well-known/appspecific/com.chrome.devtools.json", methods=["GET"])
    def chrome_devtools_json():
        return jsonify({}), 200

    # -------------------------------------------------------------
    # Lead Management & Export APIs
    # -------------------------------------------------------------
    @app.route("/api/leads", methods=["GET"])
    @jwt_required
    def get_leads_api():
        """Fetch captured leads with search filtering and summary statistics."""
        search = request.args.get("search", "").strip().lower()
        status_filter = request.args.get("status", "").strip().lower()
        start_date_str = request.args.get("start_date", "").strip()
        end_date_str = request.args.get("end_date", "").strip()

        query = BotUser.query
        if status_filter == "opted_out":
            query = query.filter_by(is_opted_out=True)
        elif status_filter == "active":
            query = query.filter_by(is_opted_out=False)

        if start_date_str:
            try:
                start_dt = datetime.strptime(start_date_str, "%Y-%m-%d")
                query = query.filter(BotUser.created_at >= start_dt)
            except ValueError:
                pass
        if end_date_str:
            try:
                end_dt = datetime.strptime(end_date_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
                query = query.filter(BotUser.created_at <= end_dt)
            except ValueError:
                pass

        if search:
            query = query.filter(
                db.or_(
                    BotUser.username.ilike(f"%{search}%"),
                    BotUser.first_name.ilike(f"%{search}%"),
                    BotUser.last_name.ilike(f"%{search}%"),
                    db.cast(BotUser.telegram_id, db.String).ilike(f"%{search}%"),
                )
            )

        users = query.order_by(BotUser.created_at.desc()).limit(300).all()
        all_users = BotUser.query.all()

        stats = {
            "total": len(all_users),
            "active": sum(1 for u in all_users if not u.is_opted_out),
            "opted_out": sum(1 for u in all_users if u.is_opted_out),
        }

        return jsonify({"ok": True, "stats": stats, "leads": [u.to_dict() for u in users]}), 200

    @app.route("/api/leads/<int:telegram_id>", methods=["GET"])
    @jwt_required
    def get_single_lead_api(telegram_id: int):
        """Fetch single lead details and their scheduled follow-up jobs."""
        user = db.session.get(BotUser, telegram_id)
        if not user:
            return jsonify({"ok": False, "error": "Lead not found"}), 404

        jobs = FollowupJob.query.filter_by(telegram_id=telegram_id).order_by(FollowupJob.step_number.asc()).all()
        events = UserEventLog.query.filter_by(telegram_id=telegram_id).order_by(UserEventLog.created_at.desc()).limit(30).all()

        return jsonify({
            "ok": True,
            "lead": user.to_dict(),
            "jobs": [j.to_dict() for j in jobs],
            "events": [e.to_dict() for e in events],
        }), 200

    @app.route("/api/leads/<int:telegram_id>/chat", methods=["GET"])
    @jwt_required
    def get_lead_chat_api(telegram_id: int):
        """Fetch chronological conversation history between this lead and the bot/admin."""
        user = db.session.get(BotUser, telegram_id)
        if not user:
            return jsonify({"ok": False, "error": "Lead not found"}), 404

        events = UserEventLog.query.filter_by(telegram_id=telegram_id).order_by(UserEventLog.created_at.asc()).all()
        chat_items = []
        for e in events:
            details_obj = {}
            if e.details:
                try:
                    details_obj = json.loads(e.details)
                except Exception:
                    details_obj = {"raw": e.details}

            time_str = e.created_at.strftime("%Y-%m-%d %H:%M:%S") if e.created_at else ""

            if e.event_type == "user_chat":
                chat_items.append({
                    "id": e.id,
                    "sender": "user",
                    "text": details_obj.get("text") or details_obj.get("raw") or "[User Message]",
                    "time": time_str,
                    "event_type": e.event_type,
                })
            elif e.event_type in ("admin_dm", "direct_message"):
                chat_items.append({
                    "id": e.id,
                    "sender": "admin",
                    "text": details_obj.get("text") or "[Direct Admin Message]",
                    "time": time_str,
                    "event_type": e.event_type,
                })
            elif e.event_type == "start":
                chat_items.append({
                    "id": e.id,
                    "sender": "system",
                    "text": "User tapped /start and registered as a lead",
                    "time": time_str,
                    "event_type": e.event_type,
                })
            elif e.event_type == "button_click":
                btn_name = details_obj.get("button_id") or e.details
                chat_items.append({
                    "id": e.id,
                    "sender": "system",
                    "text": f"User clicked button: {btn_name}",
                    "time": time_str,
                    "event_type": e.event_type,
                })
            elif e.event_type == "followup_delivered":
                step = details_obj.get("step_number", "")
                chat_items.append({
                    "id": e.id,
                    "sender": "system",
                    "text": f"Automated follow-up message #{step} delivered",
                    "time": time_str,
                    "event_type": e.event_type,
                })
            elif e.event_type == "opt_out":
                chat_items.append({
                    "id": e.id,
                    "sender": "system",
                    "text": "User opted out of automated messages (/stop)",
                    "time": time_str,
                    "event_type": e.event_type,
                })

        return jsonify({
            "ok": True,
            "lead": user.to_dict(),
            "messages": chat_items,
        }), 200

    @app.route("/api/leads/<int:telegram_id>/chat", methods=["POST"])
    @jwt_required
    def send_lead_chat_reply_api(telegram_id: int):
        """Send direct admin response to lead on Telegram and log into conversation history."""
        user = db.session.get(BotUser, telegram_id)
        if not user:
            return jsonify({"ok": False, "error": "Lead not found"}), 404

        data = request.get_json(silent=True) or {}
        text = str(data.get("text", "")).strip()
        media_urls = data.get("media_urls") or data.get("photos") or []
        if isinstance(media_urls, str):
            media_urls = [u.strip() for u in media_urls.replace(",", "\n").splitlines() if u.strip()]
        photo_url = str(data.get("photo") or data.get("image_url") or "").strip()
        if photo_url and photo_url not in media_urls:
            media_urls.insert(0, photo_url)

        if not text and not media_urls:
            return jsonify({"ok": False, "error": "Message text or media is required"}), 400

        from app.services.keyboard_service import KeyboardService
        reply_markup = KeyboardService.build_reply_keyboard()

        parse_mode = data.get("parse_mode", "HTML")
        if len(media_urls) > 1:
            msg_ok = telegram_service.send_media_group(
                chat_id=user.chat_id,
                photos=media_urls,
                caption=text,
                parse_mode=parse_mode,
            )
        elif len(media_urls) == 1:
            msg_ok = telegram_service.send_photo(
                chat_id=user.chat_id,
                photo=media_urls[0],
                caption=text,
                parse_mode=parse_mode,
                reply_markup=reply_markup,
            )
        else:
            msg_ok = telegram_service.send_message(
                chat_id=user.chat_id,
                text=text,
                parse_mode=parse_mode,
                reply_markup=reply_markup,
            )

        if not msg_ok:
            is_blocked = (
                getattr(telegram_service, "last_is_blocked", False)
                or "blocked by the user" in getattr(telegram_service, "last_error", "").lower()
                or "user is deactivated" in getattr(telegram_service, "last_error", "").lower()
            )
            if is_blocked:
                user.is_opted_out = True
                user.updated_at = utc_now()
                FollowupJob.query.filter(
                    FollowupJob.telegram_id == user.telegram_id,
                    FollowupJob.status == "pending",
                ).update({"status": "cancelled", "error_details": "User blocked bot"}, synchronize_session=False)
                try:
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                return jsonify({"ok": False, "error": "User has blocked the bot or deactivated their account. Lead marked as opted out."}), 400

            err = getattr(telegram_service, "last_error", None) or "Failed to deliver message"
            return jsonify({"ok": False, "error": err}), 500

        # Log admin reply in user event log
        event = UserEventLog(
            telegram_id=telegram_id,
            event_type="admin_dm",
            details=json.dumps({"text": text, "media": media_urls, "source": "dashboard_chat"}),
        )
        db.session.add(event)
        user.last_active_at = utc_now()
        db.session.commit()

        return jsonify({
            "ok": True,
            "message": {
                "id": event.id,
                "sender": "admin",
                "text": text,
                "time": event.created_at.strftime("%Y-%m-%d %H:%M:%S") if event.created_at else "",
                "event_type": "admin_dm",
            }
        }), 200

    @app.route("/api/leads/<int:telegram_id>/notes", methods=["POST"])
    @jwt_required
    def update_lead_notes_api(telegram_id: int):
        """Update administrative notes on a captured lead."""
        user = db.session.get(BotUser, telegram_id)
        if not user:
            return jsonify({"ok": False, "error": "Lead not found"}), 404

        data = request.get_json(silent=True) or {}
        user.notes = str(data.get("notes", "")).strip()
        user.updated_at = utc_now()
        db.session.commit()
        return jsonify({"ok": True, "lead": user.to_dict()}), 200

    @app.route("/api/leads/<int:telegram_id>/delete", methods=["POST", "DELETE"])
    @jwt_required
    def delete_lead_api(telegram_id: int):
        """Delete a lead record and its follow-up jobs."""
        user = db.session.get(BotUser, telegram_id)
        if not user:
            return jsonify({"ok": False, "error": "Lead not found"}), 404
        db.session.delete(user)
        db.session.commit()
        return jsonify({"ok": True}), 200

    @app.route("/api/leads/export", methods=["GET"])
    @jwt_required
    def export_leads_api():
        """Export leads data as CSV or JSON file."""
        export_format = request.args.get("format", "csv").strip().lower()
        start_date_str = request.args.get("start_date", "").strip()
        end_date_str = request.args.get("end_date", "").strip()

        query = BotUser.query
        if start_date_str:
            try:
                start_dt = datetime.strptime(start_date_str, "%Y-%m-%d")
                query = query.filter(BotUser.created_at >= start_dt)
            except ValueError:
                pass
        if end_date_str:
            try:
                end_dt = datetime.strptime(end_date_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
                query = query.filter(BotUser.created_at <= end_dt)
            except ValueError:
                pass

        leads = query.order_by(BotUser.created_at.desc()).all()

        if export_format == "json":
            data = [u.to_dict() for u in leads]
            return Response(
                json.dumps(data, indent=2),
                mimetype="application/json",
                headers={"Content-Disposition": f"attachment;filename=leads_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"},
            )

        # CSV format
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Telegram ID", "Full Name", "Username", "Status", "Notes", "Date Joined", "Last Active"])
        for u in leads:
            status = "Opted Out" if u.is_opted_out else "Active"
            full_name = f"{u.first_name or ''} {u.last_name or ''}".strip() or "Anonymous"
            writer.writerow([
                u.telegram_id,
                full_name,
                f"@{u.username}" if u.username else "",
                status,
                u.notes or "",
                u.created_at.strftime("%Y-%m-%d %H:%M:%S") if u.created_at else "",
                u.last_active_at.strftime("%Y-%m-%d %H:%M:%S") if u.last_active_at else "",
            ])
        output.seek(0)
        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment;filename=leads_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"},
        )

    # -------------------------------------------------------------
    # Campaign Sequence & Messages APIs (Admin Control)
    # -------------------------------------------------------------
    @app.route("/api/messages", methods=["GET"])
    @app.route("/api/campaign/messages", methods=["GET"])
    @jwt_required
    def get_messages_api():
        """Retrieve all sequence messages."""
        messages = CampaignMessage.query.order_by(CampaignMessage.step_number.asc()).all()
        return jsonify([m.to_dict() for m in messages]), 200

    @app.route("/api/messages/<int:msg_id>", methods=["POST"])
    @app.route("/api/campaign/messages/<int:msg_id>", methods=["POST"])
    @jwt_required
    def update_message_api(msg_id: int):
        """Update message copy, delays, media, or active status."""
        msg = db.session.get(CampaignMessage, msg_id)
        if not msg:
            return jsonify({"ok": False, "error": "Message not found"}), 404

        data = request.get_json(silent=True) or {}
        if "title" in data:
            msg.title = str(data["title"]).strip()
        if "delay_minutes" in data:
            try:
                msg.delay_minutes = int(data["delay_minutes"])
            except (ValueError, TypeError):
                return jsonify({"ok": False, "error": "Invalid delay_minutes"}), 400
        if "delay_seconds" in data:
            try:
                msg.delay_seconds = int(data["delay_seconds"])
            except (ValueError, TypeError):
                return jsonify({"ok": False, "error": "Invalid delay_seconds"}), 400
        if "message_text" in data:
            msg.message_text = str(data["message_text"]).strip()
        if "media_type" in data:
            msg.media_type = str(data["media_type"]).strip().lower()
        if "media_urls" in data:
            msg.media_urls = str(data["media_urls"]).strip()
        if "is_active" in data:
            msg.is_active = bool(data["is_active"])

        msg.updated_at = utc_now()
        db.session.commit()
        return jsonify({"ok": True, "message": msg.to_dict()}), 200

    @app.route("/api/messages/create", methods=["POST"])
    @app.route("/api/campaign/messages/create", methods=["POST"])
    @jwt_required
    def create_message_api():
        """Add a new follow-up step."""
        data = request.get_json(silent=True) or {}
        max_step = db.session.query(db.func.max(CampaignMessage.step_number)).scalar() or 0
        new_step_number = max_step + 1

        msg = CampaignMessage(
            step_number=new_step_number,
            title=str(data.get("title") or f"Follow-Up Step {new_step_number}"),
            delay_minutes=int(data.get("delay_minutes", 10)),
            delay_seconds=int(data.get("delay_seconds", 0)),
            message_text=str(data.get("message_text") or "Follow-up text"),
            media_type=str(data.get("media_type") or "none").lower(),
            media_urls=str(data.get("media_urls") or ""),
            is_active=bool(data.get("is_active", True)),
            sort_order=new_step_number,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        db.session.add(msg)
        db.session.commit()
        return jsonify({"ok": True, "message": msg.to_dict()}), 201

    @app.route("/api/messages/<int:msg_id>/delete", methods=["POST", "DELETE"])
    @app.route("/api/campaign/messages/<int:msg_id>/delete", methods=["POST", "DELETE"])
    @jwt_required
    def delete_message_api(msg_id: int):
        """Delete a step from the campaign sequence."""
        msg = db.session.get(CampaignMessage, msg_id)
        if not msg:
            return jsonify({"ok": False, "error": "Message not found"}), 404

        FollowupJob.query.filter_by(message_id=msg_id).update({"message_id": None})
        db.session.delete(msg)
        db.session.commit()
        return jsonify({"ok": True}), 200

    @app.route("/api/messages/reset", methods=["POST"])
    @jwt_required
    def reset_messages_api():
        """Reset messages to the default White Label Platform specification."""
        reset_campaign_messages_to_whitelabel_flow()
        return jsonify({"ok": True, "message": "Reset to default White Label sequence successful."}), 200

    # -------------------------------------------------------------
    # Dynamic Menu Buttons APIs (Admin Control)
    # -------------------------------------------------------------
    @app.route("/api/menu-buttons", methods=["GET"])
    @jwt_required
    def get_menu_buttons_api():
        """List all dynamic bottom keyboard menu buttons."""
        buttons = MenuButton.query.order_by(MenuButton.row.asc(), MenuButton.sort_order.asc()).all()
        return jsonify({"ok": True, "buttons": [b.to_dict() for b in buttons]}), 200

    @app.route("/api/menu-buttons", methods=["POST"])
    @jwt_required
    def upsert_menu_button_api():
        """Create or update a dynamic menu button (with optional URL redirect)."""
        data = request.get_json(silent=True) or {}
        btn_id = str(data.get("id") or "").strip()
        text_label = str(data.get("text") or "").strip()
        btn_type = str(data.get("type") or "reply_text").strip()
        btn_url = str(data.get("url") or "").strip()
        response_val = str(data.get("value") or "").strip()
        row = int(data.get("row", 0))
        sort_order = int(data.get("sort_order", 0))
        enabled = bool(data.get("enabled", True))
        is_single_use = bool(data.get("is_single_use", False))
        placement = str(data.get("placement") or "bottom_keyboard").strip()

        if not text_label:
            return jsonify({"ok": False, "error": "Button label text is required."}), 400

        if btn_type in ("url", "web_app") and not btn_url:
            return jsonify({"ok": False, "error": "Target redirect URL is required for URL buttons."}), 400

        if btn_type == "reply_text" and not response_val:
            return jsonify({"ok": False, "error": "Automated reply message is required for text buttons."}), 400

        if not response_val:
            if btn_url:
                response_val = f"👉 Click below to open <b>{html.escape(text_label)}</b>:"
            else:
                response_val = text_label

        if not btn_id:
            btn_id = f"btn_{uuid.uuid4().hex[:8]}"

        btn = db.session.get(MenuButton, btn_id)
        if not btn:
            btn = MenuButton(
                id=btn_id,
                text=text_label,
                type=btn_type,
                value=response_val,
                url=btn_url,
                is_single_use=is_single_use,
                placement=placement,
                row=row,
                sort_order=sort_order,
                enabled=enabled,
            )
            db.session.add(btn)
        else:
            btn.text = text_label
            btn.type = btn_type
            btn.value = response_val
            btn.url = btn_url
            btn.is_single_use = is_single_use
            btn.placement = placement
            btn.row = row
            btn.sort_order = sort_order
            btn.enabled = enabled

        db.session.commit()
        return jsonify({"ok": True, "button": btn.to_dict()}), 200

    @app.route("/api/menu-buttons/<btn_id>", methods=["DELETE"])
    @app.route("/api/menu-buttons/<btn_id>/delete", methods=["POST", "DELETE"])
    @jwt_required
    def delete_menu_button_api(btn_id: str):
        """Delete a dynamic menu button."""
        btn = db.session.get(MenuButton, btn_id)
        if not btn:
            return jsonify({"ok": False, "error": "Button not found."}), 404
        db.session.delete(btn)
        db.session.commit()
        return jsonify({"ok": True}), 200

    # -------------------------------------------------------------
    # Global Conversion Settings APIs
    # -------------------------------------------------------------
    @app.route("/api/settings", methods=["GET"])
    @jwt_required
    def get_settings_api():
        """Retrieve all global configuration settings."""
        settings = followup_service.get_global_settings()
        return jsonify(settings), 200

    @app.route("/api/settings", methods=["POST"])
    @jwt_required
    def update_settings_api():
        """Update global conversion settings."""
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "Invalid JSON object"}), 400

        for key, value in data.items():
            followup_service.update_global_setting(key, str(value))

        return jsonify({"ok": True, "settings": followup_service.get_global_settings()}), 200

    @app.route("/api/bot-profile", methods=["GET"])
    @jwt_required
    def get_bot_profile_api():
        """Get Telegram bot description, short bio, and live Telegram API status."""
        settings = followup_service.get_global_settings()
        desc = settings.get("telegram_bot_description", DEFAULT_BOT_DESCRIPTION)
        short_desc = settings.get("telegram_bot_short_description", DEFAULT_BOT_SHORT_DESCRIPTION)

        tg_live_desc = {}
        tg_live_short = {}
        try:
            tg_live_desc = telegram_service.get_my_description()
            tg_live_short = telegram_service.get_my_short_description()
        except Exception as e:
            logger.warning(f"Failed to fetch live bot description from Telegram: {e}")

        return jsonify({
            "ok": True,
            "description": desc,
            "short_description": short_desc,
            "telegram_live_description": tg_live_desc.get("result", {}).get("description", ""),
            "telegram_live_short_description": tg_live_short.get("result", {}).get("short_description", ""),
        }), 200

    @app.route("/api/bot-profile", methods=["POST"])
    @jwt_required
    def update_bot_profile_api():
        """Update Telegram bot description and short bio, syncing to Telegram API (allows clearing)."""
        data = request.get_json(silent=True) or {}
        description = str(data.get("description", "")).strip()[:512]
        short_description = str(data.get("short_description", "")).strip()[:120]
        sync_telegram = bool(data.get("sync_telegram", True))

        followup_service.update_global_setting("telegram_bot_description", description)
        followup_service.update_global_setting("telegram_bot_short_description", short_description)

        tg_res = {"ok": True}
        if sync_telegram and telegram_service:
            # Passing empty string to set_my_description removes the description on Telegram
            res_desc = telegram_service.set_my_description(description)
            res_short = telegram_service.set_my_short_description(short_description)
            if not res_desc.get("ok"):
                return jsonify({
                    "ok": False,
                    "error": f"Saved locally, but Telegram API rejected description: {res_desc.get('description') or res_desc}",
                }), 400
            tg_res = res_desc

        return jsonify({
            "ok": True,
            "message": "Bot description & bio updated and synced with Telegram successfully.",
            "description": description,
            "short_description": short_description,
            "telegram_result": tg_res,
        }), 200

    @app.route("/api/bot-profile", methods=["DELETE"])
    @jwt_required
    def delete_bot_profile_api():
        """Remove bot description and bio from Telegram and database."""
        followup_service.update_global_setting("telegram_bot_description", "")
        followup_service.update_global_setting("telegram_bot_short_description", "")
        if telegram_service:
            telegram_service.set_my_description("")
            telegram_service.set_my_short_description("")
        return jsonify({
            "ok": True,
            "message": "Bot description and bio removed from Telegram successfully.",
        }), 200

    # -------------------------------------------------------------
    # Follow-Up Scheduling Queue APIs
    # -------------------------------------------------------------
    @app.route("/api/jobs", methods=["GET"])
    @jwt_required
    def get_followup_jobs_api():
        """View scheduled follow-up jobs."""
        status_filter = request.args.get("status", "").strip().lower()
        query = FollowupJob.query
        if status_filter and status_filter != "all":
            query = query.filter_by(status=status_filter)

        jobs = query.order_by(FollowupJob.scheduled_at.desc()).limit(150).all()
        results = []
        for j in jobs:
            u = db.session.get(BotUser, j.telegram_id)
            d = j.to_dict()
            d["user_name"] = f"{u.first_name or ''} {u.last_name or ''}".strip() if u else ""
            d["username"] = u.username if u else ""
            results.append(d)
        return jsonify(results), 200

    @app.route("/api/jobs/<int:job_id>/trigger", methods=["POST"])
    @jwt_required
    def trigger_job_now_api(job_id: int):
        """Force immediate execution of a scheduled job."""
        status = followup_service.execute_single_job(job_id)
        return jsonify({"ok": True, "status": status}), 200

    @app.route("/api/jobs/<int:job_id>/cancel", methods=["POST"])
    @jwt_required
    def cancel_job_api(job_id: int):
        """Cancel a pending job."""
        job = db.session.get(FollowupJob, job_id)
        if not job:
            return jsonify({"ok": False, "error": "Job not found"}), 404
        job.status = "cancelled"
        job.error_details = "Cancelled manually by administrator"
        job.updated_at = utc_now()
        db.session.commit()
        return jsonify({"ok": True}), 200

    @app.route("/api/jobs/process-due", methods=["POST"])
    @jwt_required
    def process_due_jobs_api():
        """Manually trigger check and dispatch of all due jobs."""
        results = followup_service.process_due_jobs(limit=100)
        return jsonify({"ok": True, "results": results}), 200

    # -------------------------------------------------------------
    # Direct Chat & Broadcast APIs
    # -------------------------------------------------------------
    @app.route("/api/send-message", methods=["POST"])
    @jwt_required
    def send_direct_message_api():
        data = request.get_json(silent=True) or {}
        chat_id = data.get("chat_id") or data.get("telegram_id")
        text = (data.get("text") or data.get("message") or "").strip()
        media_urls = data.get("media_urls") or data.get("photos") or []
        if isinstance(media_urls, str):
            media_urls = [u.strip() for u in media_urls.replace(",", "\n").splitlines() if u.strip()]
        photo_url = (data.get("photo") or data.get("image_url") or "").strip()
        if photo_url and photo_url not in media_urls:
            media_urls.insert(0, photo_url)
        video_url = (data.get("video") or data.get("video_url") or "").strip()
        parse_mode = data.get("parse_mode", "HTML")

        if not chat_id:
            return jsonify({"ok": False, "error": "chat_id is required"}), 400

        from app.services.keyboard_service import KeyboardService
        reply_markup = KeyboardService.build_reply_keyboard()

        msg_ok = False
        if len(media_urls) > 1:
            msg_ok = telegram_service.send_media_group(chat_id, media_urls, caption=text, parse_mode=parse_mode)
        elif len(media_urls) == 1:
            msg_ok = telegram_service.send_photo(chat_id, media_urls[0], caption=text, parse_mode=parse_mode, reply_markup=reply_markup)
        elif video_url:
            msg_ok = telegram_service.send_video(chat_id, video_url, caption=text, parse_mode=parse_mode, reply_markup=reply_markup)
        elif text:
            msg_ok = telegram_service.send_message(chat_id, text, parse_mode=parse_mode, reply_markup=reply_markup)

        if not msg_ok:
            is_blocked = (
                getattr(telegram_service, "last_is_blocked", False)
                or "blocked by the user" in getattr(telegram_service, "last_error", "").lower()
                or "user is deactivated" in getattr(telegram_service, "last_error", "").lower()
            )
            if is_blocked:
                bu = BotUser.query.filter(db.or_(BotUser.chat_id == chat_id, BotUser.telegram_id == chat_id)).first()
                if bu:
                    bu.is_opted_out = True
                    bu.updated_at = utc_now()
                    FollowupJob.query.filter(
                        FollowupJob.telegram_id == bu.telegram_id,
                        FollowupJob.status == "pending",
                    ).update({"status": "cancelled", "error_details": "User blocked bot"}, synchronize_session=False)
                    try:
                        db.session.commit()
                    except Exception:
                        db.session.rollback()
                return jsonify({"ok": False, "error": "Target user has blocked the bot or is deactivated. Lead marked as opted out."}), 400

            return jsonify({
                "ok": False,
                "error": getattr(telegram_service, "last_error", None) or "Failed to deliver message"
            }), 500

        try:
            db.session.add(UserEventLog(
                telegram_id=int(chat_id),
                event_type="admin_dm",
                details=json.dumps({"text": text, "media": media_urls, "video": video_url, "source": "dashboard_dm"}),
            ))
            db.session.commit()
        except Exception:
            pass

        return jsonify({"ok": True}), 200

    @app.route("/api/broadcast", methods=["POST"])
    @jwt_required
    def broadcast_message():
        data = request.get_json(silent=True) or {}
        message_text = (data.get("message") or data.get("caption") or "").strip()
        media_urls = data.get("media_urls") or data.get("photos") or []
        if isinstance(media_urls, str):
            media_urls = [u.strip() for u in media_urls.replace(",", "\n").splitlines() if u.strip()]
        photo_url = (data.get("photo") or data.get("image_url") or "").strip()
        if photo_url and photo_url not in media_urls:
            media_urls.insert(0, photo_url)
        video_url = (data.get("video") or data.get("video_url") or "").strip()
        parse_mode = data.get("parse_mode", "HTML")

        if not message_text and not media_urls and not video_url:
            return jsonify({"ok": False, "error": "Either 'message', 'photo', or 'video' must be provided"}), 400

        recipients = {}
        for bu in BotUser.query.filter(BotUser.is_opted_out == False).all():
            if bu.chat_id:
                recipients[bu.chat_id] = f"{bu.first_name} {bu.last_name or ''}".strip()

        from app.services.keyboard_service import KeyboardService
        reply_markup = KeyboardService.build_reply_keyboard()

        total_users = len(recipients)
        sent = 0
        failed = 0

        for cid in recipients.keys():
            step_ok = False
            if len(media_urls) > 1:
                step_ok = telegram_service.send_media_group(cid, media_urls, caption=message_text, parse_mode=parse_mode)
            elif len(media_urls) == 1:
                step_ok = telegram_service.send_photo(cid, media_urls[0], caption=message_text, parse_mode=parse_mode, reply_markup=reply_markup)
            elif video_url:
                step_ok = telegram_service.send_video(cid, video_url, caption=message_text, parse_mode=parse_mode, reply_markup=reply_markup)
            elif message_text:
                step_ok = telegram_service.send_message(cid, message_text, parse_mode=parse_mode, reply_markup=reply_markup)

            if step_ok:
                sent += 1
            else:
                failed += 1
                is_blocked = (
                    getattr(telegram_service, "last_is_blocked", False)
                    or "blocked by the user" in getattr(telegram_service, "last_error", "").lower()
                    or "user is deactivated" in getattr(telegram_service, "last_error", "").lower()
                )
                if is_blocked:
                    bu = BotUser.query.filter_by(chat_id=cid).first()
                    if bu:
                        bu.is_opted_out = True
                        bu.updated_at = utc_now()
                        FollowupJob.query.filter(
                            FollowupJob.telegram_id == bu.telegram_id,
                            FollowupJob.status == "pending",
                        ).update({"status": "cancelled", "error_details": "User blocked bot"}, synchronize_session=False)

        try:
            db.session.commit()
        except Exception:
            db.session.rollback()

        return jsonify({
            "ok": True,
            "total_users": total_users,
            "sent": sent,
            "failed": failed,
        }), 200

    @app.route("/api/upload", methods=["POST", "OPTIONS"])
    @jwt_required
    def upload_media_api():
        """Upload single or multiple media files for follow-ups, chat, or broadcasts."""
        uploaded_files = []
        raw_files = request.files.getlist("files")
        if not raw_files:
            raw_files = request.files.getlist("file")
        if not raw_files:
            single = (
                request.files.get("file")
                or request.files.get("image")
                or request.files.get("photo")
                or request.files.get("media")
            )
            if single and single.filename:
                raw_files = [single]

        upload_dir = Config.DATA_DIR / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)

        # Support remote URLs ingestion if JSON payload is sent
        if not raw_files and request.is_json:
            json_data = request.get_json(silent=True) or {}
            remote_urls = json_data.get("urls") or ([json_data["url"]] if json_data.get("url") else [])
            for rurl in remote_urls:
                rurl = str(rurl).strip()
                if not rurl:
                    continue
                try:
                    r = requests.get(rurl, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
                    if r.status_code == 200:
                        guessed_ext = mimetypes.guess_extension(r.headers.get("Content-Type", "")) or ".jpg"
                        safe_name = f"{uuid.uuid4().hex[:8]}_remote{guessed_ext}"
                        dest_path = upload_dir / safe_name
                        with open(dest_path, "wb") as f:
                            f.write(r.content)
                        uploaded_files.append({
                            "filename": safe_name,
                            "file_path": f"data/uploads/{safe_name}",
                            "url": f"/api/uploads/{safe_name}",
                            "media_type": "photo",
                        })
                except Exception as e:
                    logger.warning(f"Failed to ingest remote URL {rurl}: {e}")

        for file in raw_files:
            if not file or not file.filename:
                continue
            ext = Path(file.filename).suffix.lower()
            safe_name = f"{uuid.uuid4().hex[:8]}_{Path(file.filename).name.replace(' ', '_')}"
            dest_path = upload_dir / safe_name
            file.save(str(dest_path))

            rel_path = f"data/uploads/{safe_name}"
            web_url = f"/api/uploads/{safe_name}"
            uploaded_files.append({
                "filename": safe_name,
                "file_path": rel_path,
                "url": web_url,
                "media_type": "video" if ext in {".mp4", ".mov"} else "photo",
            })

        if not uploaded_files:
            return jsonify({"ok": False, "error": "No files uploaded"}), 400

        first = uploaded_files[0]
        return jsonify({
            "ok": True,
            "filename": first["filename"],
            "file_path": first["file_path"],
            "url": first["url"],
            "media_type": first["media_type"],
            "files": uploaded_files,
            "urls": [f["url"] for f in uploaded_files],
        }), 200

    @app.route("/api/uploads/<path:filename>", methods=["GET"])
    def get_uploaded_file(filename):
        """Serve uploaded media files."""
        upload_dir = Config.DATA_DIR / "uploads"
        return send_from_directory(str(upload_dir), filename)

    # -------------------------------------------------------------
    # Telegram Webhook Endpoint
    # -------------------------------------------------------------
    @app.route("/telegram/webhook", methods=["POST"])
    def telegram_webhook():
        secret_header = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        expected_secret = app.config.get("TELEGRAM_WEBHOOK_SECRET")

        if expected_secret and secret_header != expected_secret:
            logger.warning("Rejected webhook update: Secret token mismatch.")
            return jsonify({"ok": False, "error": "Unauthorized"}), 403

        if not request.is_json:
            return jsonify({"ok": False, "error": "JSON expected"}), 400

        data = request.get_json(silent=True)
        if not data or not isinstance(data, dict):
            return jsonify({"ok": False, "error": "Empty payload"}), 400

        try:
            bot_logic.handle_update(data)
        except Exception as e:
            logger.exception(f"Unhandled exception processing update: {e}")

        return jsonify({"ok": True}), 200

    @app.route("/health", methods=["GET"])
    def health_check():
        leads_count = BotUser.query.count()
        pending_jobs = FollowupJob.query.filter_by(status="pending").count()
        return (
            jsonify(
                {
                    "status": "healthy",
                    "timestamp": utc_now().isoformat(),
                    "leads_count": leads_count,
                    "pending_followup_jobs": pending_jobs,
                    "database_uri": str(app.config.get("SQLALCHEMY_DATABASE_URI", "")).split("@")[-1],
                    "telegram_token_configured": bool(app.config.get("TELEGRAM_BOT_TOKEN")),
                }
            ),
            200,
        )

    # Backwards-compatible stubs for legacy routes if needed
    @app.route("/api/users", methods=["GET"])
    @jwt_required
    def get_users_api():
        return jsonify(storage.get_all_users()), 200

    @app.route("/api/submissions", methods=["GET"])
    @jwt_required
    def get_submissions_stub():
        return jsonify([]), 200

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(500)
    def internal_error(e):
        logger.error(f"Internal server error: {e}")
        return jsonify({"error": "Internal server error"}), 500

    return app
