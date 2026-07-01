"""Application configuration."""
import os
from datetime import timedelta

from cachelib import SimpleCache


class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///unisub.db")
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False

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
