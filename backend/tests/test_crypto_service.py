"""Tests for subscription URL encryption keys loaded from the environment."""

import pytest
from cryptography.fernet import Fernet

from app.config import load_environment
from app.services.crypto_service import decrypt_url, encrypt_url


def test_missing_encryption_key_is_rejected(monkeypatch):
    monkeypatch.delenv("SUBSCRIPTION_ENCRYPTION_KEY", raising=False)
    monkeypatch.setenv("FLASK_ENV", "development")

    with pytest.raises(
        RuntimeError,
        match=r"SUBSCRIPTION_ENCRYPTION_KEY must be set in backend/\.env",
    ):
        encrypt_url("https://example.com/subscription")


def test_encryption_key_loaded_from_dotenv_round_trips(monkeypatch, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        f"SUBSCRIPTION_ENCRYPTION_KEY={Fernet.generate_key().decode()}\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("SUBSCRIPTION_ENCRYPTION_KEY", raising=False)
    assert load_environment(env_file)

    encrypted = encrypt_url("https://example.com/subscription")

    assert decrypt_url(encrypted) == "https://example.com/subscription"


def test_invalid_encryption_key_is_rejected(monkeypatch):
    monkeypatch.setenv("SUBSCRIPTION_ENCRYPTION_KEY", "invalid")

    with pytest.raises(
        RuntimeError,
        match="SUBSCRIPTION_ENCRYPTION_KEY is not a valid Fernet key",
    ):
        encrypt_url("https://example.com/subscription")
