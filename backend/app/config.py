"""Application configuration."""
import os
from datetime import timedelta
from pathlib import Path

from cachelib import SimpleCache
from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"


def load_environment(dotenv_path: str | Path = ENV_FILE) -> bool:
    """Load backend/.env while preserving explicitly exported variables."""
    return load_dotenv(dotenv_path=dotenv_path, override=False)


load_environment()


class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///unisub.db")
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    REDIS_KEY_PREFIX = os.environ.get("REDIS_KEY_PREFIX", "unisub")

    SUBSCRIPTION_ENCRYPTION_KEY = os.environ.get("SUBSCRIPTION_ENCRYPTION_KEY", "")

    SESSION_TYPE = os.environ.get("SESSION_TYPE", "cachelib")
    SESSION_CACHELIB = SimpleCache(
        default_timeout=int(os.environ.get("SESSION_TIMEOUT_SECONDS", "3600"))
    )
    SESSION_FILE_DIR = os.environ.get("SESSION_FILE_DIR", "./flask_session")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_PERMANENT = False
    PERMANENT_SESSION_LIFETIME = timedelta(
        seconds=int(os.environ.get("SESSION_TIMEOUT_SECONDS", "3600"))
    )

    FLASK_HOST = os.environ.get("FLASK_HOST", "0.0.0.0")
    FLASK_PORT = int(os.environ.get("FLASK_PORT", "5001"))

    JSON_AS_ASCII = False


class DevelopmentConfig(Config):
    DEBUG = True
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_SAMESITE = "Lax"


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}


def get_config():
    env = os.environ.get("FLASK_ENV", "development")
    return config_map.get(env, DevelopmentConfig)
