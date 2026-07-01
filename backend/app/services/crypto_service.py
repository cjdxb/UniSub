"""Subscription URL encryption/decryption using Fernet."""
import os

from cryptography.fernet import Fernet, InvalidToken


def _get_fernet() -> Fernet:
    key = os.environ.get("SUBSCRIPTION_ENCRYPTION_KEY", "")
    if not key:
        # Generate an ephemeral key for development (data lost on restart)
        import warnings
        warnings.warn(
            "SUBSCRIPTION_ENCRYPTION_KEY not set; using ephemeral key. "
            "Set this variable in production!",
            RuntimeWarning,
            stacklevel=3,
        )
        key = Fernet.generate_key().decode()
        os.environ["SUBSCRIPTION_ENCRYPTION_KEY"] = key
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_url(url: str) -> str:
    """Encrypt a subscription URL and return a base64 token."""
    return _get_fernet().encrypt(url.encode()).decode()


def decrypt_url(token: str) -> str:
    """Decrypt an encrypted URL token back to the plain URL."""
    try:
        return _get_fernet().decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Failed to decrypt URL: invalid token") from exc
