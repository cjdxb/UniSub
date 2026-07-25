"""Subscription URL encryption/decryption using Fernet."""
import os

from cryptography.fernet import Fernet, InvalidToken


_KEY_ENV = "SUBSCRIPTION_ENCRYPTION_KEY"


def _get_fernet() -> Fernet:
    key = os.environ.get(_KEY_ENV, "").strip()
    if not key:
        raise RuntimeError(
            "SUBSCRIPTION_ENCRYPTION_KEY must be set in backend/.env"
        )
    try:
        return Fernet(key.encode())
    except (TypeError, ValueError) as exc:
        raise RuntimeError(
            "SUBSCRIPTION_ENCRYPTION_KEY is not a valid Fernet key"
        ) from exc


def encrypt_url(url: str) -> str:
    """Encrypt a subscription URL and return a base64 token."""
    return _get_fernet().encrypt(url.encode()).decode()


def decrypt_url(token: str) -> str:
    """Decrypt an encrypted URL token back to the plain URL."""
    try:
        return _get_fernet().decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Failed to decrypt URL: invalid token") from exc
