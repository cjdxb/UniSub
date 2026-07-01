"""Token generation and hashing utilities."""
import hashlib
import secrets


def generate_token() -> str:
    """Generate a URL-safe random token."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Return SHA-256 hex digest of a token."""
    return hashlib.sha256(token.encode()).hexdigest()


def display_token(token: str) -> str:
    """Return a redacted display string (first 4 + '...' + last 4)."""
    if len(token) <= 8:
        return token
    return token[:4] + "..." + token[-4:]
