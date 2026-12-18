import json
import logging
import os
import subprocess
import sys
import threading
import time
from app import create_app
from app.config import Config

logger = logging.getLogger(__name__)

app = create_app(Config)


def print_help():
    print("""
Telegram White Label Trading Bot - Server Management CLI
-----------------------------------------------------------
Usage:
  python run.py                         Start Long Polling + Web Dashboard + Follow-Up Scheduler (Turnkey)
  python run.py poll                    Start Telegram Polling bot only
  python run.py web                     Start Flask Web Dashboard only
  python run.py scheduler               Start Standalone Follow-Up Scheduler loop
  python run.py process-due             Check and process due follow-up jobs once, then exit
  python run.py celery-worker           Start Celery worker process
  python run.py celery-beat             Start Celery Beat periodic scheduler process
  python run.py init-db                 Initialize MySQL / SQLite schema and seed messages
  python run.py set-webhook <URL>       Register public Telegram webhook URL
  python run.py get-webhook             Inspect current Telegram webhook status
  python run.py delete-webhook          Remove Telegram webhook
  python run.py show-leads              Display all captured leads and their status
  python run.py create-superadmin <U> <P> Create or reset a Superadmin account
  python run.py list-admins             List all registered administrator accounts
  python run.py list-bots               List all registered bot accounts and active status
  python run.py activate-bot <BOT_ID>   Activate a bot account (deactivates others)
  python run.py send <CHAT_ID> "<MSG>"  Send direct text message to a user
""")


def get_active_bot_token() -> str:
    """Helper to dynamically fetch active bot token from database, service, or configuration."""
    with app.app_context():
        try:
            from app.models.bot_account import BotAccount
            active = BotAccount.get_active()
            if active and active.bot_token:
                return active.bot_token
        except Exception:
            pass
    return app.telegram_service.token or Config.TELEGRAM_BOT_TOKEN or ""


def run_polling_loop(stop_event: threading.Event):
    """Background polling worker that fetches and processes updates from Telegram."""
    token = get_active_bot_token()
    if token and app.telegram_service.token != token:
        app.telegram_service.set_token(token)

    if not app.telegram_service.token:
        print("⚠️ Warning: No active Telegram bot token found in database or .env. Polling cannot start.")
        return

    print("🤖 Telegram Polling Engine: Active (Long polling Telegram API...)")
    offset = None
    while not stop_event.is_set():
        try:
            with app.app_context():
                # Dynamically sync token if active bot changed in DB
                from app.models.bot_account import BotAccount
                try:
                    active = BotAccount.get_active()
                    if active and active.bot_token and active.bot_token != app.telegram_service.token:
                        app.telegram_service.set_token(active.bot_token)
                        logger.info(f"Swapped polling worker token to bot '{active.name}' (@{active.bot_username})")
                except Exception:
                    pass

                if not app.telegram_service.token:
                    time.sleep(2)
                    continue

                updates = app.telegram_service.get_updates(offset=offset, timeout=20)
                for update in updates:
                    if stop_event.is_set():
                        break
                    app.bot_logic.handle_update(update)
                    offset = update["update_id"] + 1
        except Exception as e:
            if not stop_event.is_set():
                logger.warning(f"Polling loop retry: {e}")
                time.sleep(2)


def run_scheduler_loop(stop_event: threading.Event):
    """Background loop that periodically executes due follow-up jobs (runs standalone without Redis)."""
    print("⏰ Follow-Up Scheduler Engine: Active (checking due jobs every 2s for instant/delayed delivery...)")
    while not stop_event.is_set():
        try:
            with app.app_context():
                res = app.followup_service.process_due_jobs()
                if res.get("sent", 0) > 0:
                    print(f"📤 Follow-up scheduler delivered {res['sent']} message(s)")
        except Exception as e:
            if not stop_event.is_set():
                logger.warning(f"Scheduler loop error: {e}")
        stop_event.wait(2)


if __name__ == "__main__":
    args = sys.argv[1:]

    # Default command: Start Polling + Scheduler + Web Dashboard together
    if not args or args[0] in ("start", "all"):
        print("=" * 65)
        print("🚀 Telegram Onboarding & Follow-Up Engine - Server Startup")
        print("📌 Mode: Full Server (Long Polling + Follow-Up Scheduler + Web Dashboard)")
        print(f"🗄️  Database URI: {Config.SQLALCHEMY_DATABASE_URI.split('@')[-1]}")
        print(f"🌐 Dashboard URL: http://{Config.HOST}:{Config.PORT}")
        print("=" * 65)

        with app.app_context():
            app.db.create_all()
            print("✅ Database tables and campaign sequence verified.")

        active_token = get_active_bot_token()
        if active_token:
            app.telegram_service.set_token(active_token)
            try:
                print("🔄 Preparing Telegram connection (clearing active webhooks)...")
                app.telegram_service.delete_webhook()
            except Exception as e:
                print(f"⚠️ Notice: Could not sync with Telegram API: {e}")

        stop_event = threading.Event()

        # 1. Background Polling Thread
        if app.telegram_service.token:
            polling_thread = threading.Thread(
                target=run_polling_loop,
                args=(stop_event,),
                name="TelegramPollingWorker",
                daemon=True,
            )
            polling_thread.start()
        else:
            print("⚠️ Telegram Polling Bot not started (No bot token configured in database or .env).")

        # 2. Background Follow-Up Scheduler Thread
        scheduler_thread = threading.Thread(
            target=run_scheduler_loop,
            args=(stop_event,),
            name="FollowupSchedulerWorker",
            daemon=True,
        )
        scheduler_thread.start()

        # 3. Start Flask Web Dashboard on main thread
        print(f"\n🌐 Web Dashboard is LIVE at: http://{Config.HOST}:{Config.PORT}")
        print(f"🤖 Bot is LIVE on Telegram: @{Config.TELEGRAM_BOT_USERNAME or 'your_bot'}")
        print("Press Ctrl+C to stop all services gracefully.\n")

        try:
            app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG, use_reloader=False)
        except (KeyboardInterrupt, SystemExit):
            print("\n🛑 Shutting down gracefully...")
            stop_event.set()
            print("👋 Server stopped.")

    elif args[0] in ("poll", "worker"):
        active_token = get_active_bot_token()
        if active_token:
            app.telegram_service.set_token(active_token)
        if not app.telegram_service.token:
            print("❌ Error: No active Telegram bot token found in database or .env!")
            sys.exit(1)

        print("🔄 Removing any active webhook to enable polling mode...")
        app.telegram_service.delete_webhook()
        print("🚀 Long polling started! Send messages to your bot on Telegram.")
        stop_event = threading.Event()
        try:
            run_polling_loop(stop_event)
        except KeyboardInterrupt:
            stop_event.set()
            print("\n🛑 Polling stopped.")

    elif args[0] == "scheduler":
        print("🚀 Starting Standalone Follow-Up Scheduler loop...")
        stop_event = threading.Event()
        try:
            run_scheduler_loop(stop_event)
        except KeyboardInterrupt:
            stop_event.set()
            print("\n🛑 Scheduler stopped.")

    elif args[0] == "process-due":
        print("🔍 Checking and processing all due follow-up jobs...")
        with app.app_context():
            res = app.followup_service.process_due_jobs()
            print(f"Result: {json.dumps(res, indent=2)}")

    elif args[0] == "celery-worker":
        print("🚀 Starting Celery Worker for Follow-Up Bot...")
        pool_flag = ["--pool=solo"] if sys.platform.startswith("win") else []
        cmd = [sys.executable, "-m", "celery", "-A", "app.tasks.celery_app", "worker", "-l", "info"] + pool_flag
        subprocess.run(cmd)

    elif args[0] == "celery-beat":
        print("⏰ Starting Celery Beat Periodic Scheduler...")
        cmd = [sys.executable, "-m", "celery", "-A", "app.tasks.celery_app", "beat", "-l", "info"]
        subprocess.run(cmd)

    elif args[0] == "web":
        print(f"🚀 Starting Web Dashboard on http://{Config.HOST}:{Config.PORT}")
        app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)

    elif args[0] == "init-db":
        print(f"🔧 Initializing database schema at {Config.SQLALCHEMY_DATABASE_URI.split('@')[-1]} ...")
        with app.app_context():
            app.db.create_all()
        print("✅ Database schema initialized and White Label default messages verified!")

    elif args[0] == "show-leads":
        with app.app_context():
            from app.models import BotUser
            leads = BotUser.query.all()
            print(f"\n📊 Total Leads in Database: {len(leads)}\n")
            for l in leads:
                print(f"  • {l.telegram_id} | {l.first_name} {l.last_name or ''} (@{l.username}) | Status: {l.lead_status}")

    elif args[0] == "create-superadmin":
        if len(args) < 3:
            print("Usage: python run.py create-superadmin <USERNAME> <PASSWORD>")
            sys.exit(1)
        username = args[1].strip()
        password = args[2].strip()
        if len(password) < 6:
            print("❌ Password must be at least 6 characters long.")
            sys.exit(1)
        with app.app_context():
            from app.models import AdminUser, db
            admin = AdminUser.query.filter_by(username=username).first()
            if admin:
                admin.set_password(password)
                admin.role = "superadmin"
                admin.is_active = True
                db.session.commit()
                print(f"✅ Existing admin '{username}' updated to superadmin and password reset successfully!")
            else:
                admin = AdminUser(username=username, role="superadmin", is_active=True)
                admin.set_password(password)
                db.session.add(admin)
                db.session.commit()
                print(f"🎉 Superadmin account '{username}' created successfully!")

    elif args[0] == "list-admins":
        with app.app_context():
            from app.models import AdminUser
            admins = AdminUser.query.all()
            print(f"\n👑 Total Admins: {len(admins)}\n")
            for a in admins:
                status = "Active" if a.is_active else "Disabled"
                last_log = a.last_login_at.strftime("%Y-%m-%d %H:%M:%S") if a.last_login_at else "Never"
                print(f"  • ID #{a.id} | {a.username} | Role: {a.role.upper()} | Status: {status} | Last Login: {last_log}")

    elif args[0] == "list-bots":
        with app.app_context():
            from app.models import BotAccount
            bots = BotAccount.query.order_by(BotAccount.id.asc()).all()
            print(f"\n🤖 Total Configured Bots: {len(bots)}\n")
            for b in bots:
                active_badge = "🟢 ACTIVE (LIVE)" if b.is_active else "⚪ Inactive"
                masked_tok = f"{b.bot_token[:6]}...{b.bot_token[-4:]}" if len(b.bot_token) > 12 else b.bot_token
                print(f"  • ID #{b.id} | {b.name} (@{b.bot_username or 'unknown'}) | {active_badge} | Token: {masked_tok}")

    elif args[0] == "activate-bot":
        if len(args) < 2:
            print("Usage: python run.py activate-bot <BOT_ID>")
            sys.exit(1)
        try:
            bot_id = int(args[1])
        except ValueError:
            print("❌ BOT_ID must be an integer.")
            sys.exit(1)
        with app.app_context():
            from app.bots.service import BotManagerService
            service = BotManagerService(telegram_service=app.telegram_service)
            ok, res = service.activate_bot(bot_id)
            if ok:
                print(f"✅ Bot #{res.id} '{res.name}' (@{res.bot_username}) is now ACTIVE! Live Telegram operations switched.")
            else:
                print(f"❌ Failed to activate bot: {res}")

    elif args[0] == "set-webhook":
        target_url = args[1] if len(args) > 1 else Config.TELEGRAM_WEBHOOK_URL
        if not target_url:
            print("Error: Please provide a webhook URL. e.g.: python run.py set-webhook https://yourdomain.com/telegram/webhook")
            sys.exit(1)
        res = app.telegram_service.set_webhook(target_url, secret_token=Config.TELEGRAM_WEBHOOK_SECRET)
        print(f"Result: {json.dumps(res, indent=2)}")

    elif args[0] == "delete-webhook":
        res = app.telegram_service.delete_webhook()
        print(f"Result: {json.dumps(res, indent=2)}")

    elif args[0] == "send":
        if len(args) < 3:
            print("Usage: python run.py send <CHAT_ID> \"<MESSAGE>\"")
            sys.exit(1)
        ok = app.telegram_service.send_message(args[1], args[2])
        print(f"Result: {'✅ Delivered' if ok else '❌ Delivery failed'}")

    elif args[0] in ("-h", "--help", "help"):
        print_help()

    else:
        print(f"Unknown command: {args[0]}")
        print_help()
