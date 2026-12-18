import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy.pool import StaticPool

# Base directory of the repository
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base application configuration."""

    BASE_DIR = BASE_DIR
    SECRET_KEY = os.getenv("SECRET_KEY", "local-dev-secret-key-change-in-production")

    # JWT Authentication & Admin Configuration
    AUTH_REQUIRED = True
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", 24))
    DEFAULT_SUPERADMIN_USERNAME = os.getenv("DEFAULT_SUPERADMIN_USERNAME", "admin").strip()
    DEFAULT_SUPERADMIN_PASSWORD = os.getenv("DEFAULT_SUPERADMIN_PASSWORD", "Admin@12345").strip()

    # Telegram Configuration
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    TELEGRAM_BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "").strip().lstrip("@")
    TELEGRAM_BOT_NAME = os.getenv("TELEGRAM_BOT_NAME", "User Information Bot").strip()
    SUPPORT_TELEGRAM_USERNAME = os.getenv("SUPPORT_TELEGRAM_USERNAME", "").strip().lstrip("@")
    TELEGRAM_WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "local_webhook_secret_verification_token").strip()
    TELEGRAM_WEBHOOK_URL = os.getenv("TELEGRAM_WEBHOOK_URL", "").strip()

    # Server Configuration
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 5000))
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

    # Database Configuration (SQLite by default or MySQL from DATABASE_URL)
    _raw_db_url = os.getenv("DATABASE_URL", "").strip()
    if not _raw_db_url:
        _raw_db_url = f"sqlite:///{(BASE_DIR / 'data' / 'bot.db').resolve().as_posix()}"
    elif _raw_db_url.startswith("sqlite:///") and not _raw_db_url.startswith("sqlite:///:memory:"):
        sub_path = _raw_db_url.replace("sqlite:///", "")
        if not Path(sub_path).is_absolute():
            _raw_db_url = f"sqlite:///{(BASE_DIR / sub_path).resolve().as_posix()}"

    SQLALCHEMY_DATABASE_URI = _raw_db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    if _raw_db_url.startswith("sqlite"):
        SQLALCHEMY_ENGINE_OPTIONS = {
            "connect_args": {"check_same_thread": False},
        }
    else:
        SQLALCHEMY_ENGINE_OPTIONS = {
            "pool_pre_ping": True,
            "pool_recycle": 280,
        }

    # Data directory
    DATA_DIR = BASE_DIR / "data"

    TESTING = False


class TestConfig(Config):
    """Configuration used during automated tests (runs purely in-memory)."""

    TESTING = True
    AUTH_REQUIRED = False
    DEBUG = False
    TELEGRAM_BOT_TOKEN = ""
    TELEGRAM_BOT_USERNAME = "test_bot"
    TELEGRAM_BOT_NAME = "Test Bot"
    SUPPORT_TELEGRAM_USERNAME = "test_support"
    DATA_DIR = BASE_DIR / "tests" / "test_data"
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {"check_same_thread": False},
        "poolclass": StaticPool,
    }
