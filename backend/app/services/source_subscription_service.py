"""SourceSubscription CRUD and URL management."""
import hashlib
import logging
from urllib.parse import urlparse

from app.extensions import db_session
from app.errors import ErrorCode
from app.models.source_subscription import SourceSubscription
from app.services.crypto_service import encrypt_url, decrypt_url
from app.services.ssrf_guard import SSRFError, check_url

logger = logging.getLogger(__name__)


def _hash_url(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()


def _make_display(url: str) -> str:
    """Return a display string: scheme+host + redacted path digest."""
    parsed = urlparse(url)
    host_part = f"{parsed.scheme}://{parsed.netloc}"
    # Short digest for the rest of the URL (path + query)
    rest = parsed.path + ("?" + parsed.query if parsed.query else "")
    if rest and rest != "/":
        digest = hashlib.sha256(rest.encode()).hexdigest()[:8]
        return f"{host_part}/...{digest}"
    return host_part


class SourceSubscriptionError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def create_source_subscription(user_id: str, name: str, url: str, user_agent: str = None) -> SourceSubscription:
    """Create a new source subscription for a user."""
    # SSRF check
    try:
        check_url(url)
    except SSRFError as exc:
        raise SourceSubscriptionError(exc.code, str(exc)) from exc

    src = SourceSubscription(
        user_id=user_id,
        name=name,
        source_url_hash=_hash_url(url),
        source_url_encrypted=encrypt_url(url),
        url_display=_make_display(url),
        user_agent=user_agent,
        enabled=True,
    )
    db_session.add(src)
    db_session.commit()
    return src


def update_source_subscription(src: SourceSubscription, data: dict) -> SourceSubscription:
    """Update mutable fields of a source subscription."""
    if "name" in data:
        src.name = data["name"]
    if "userAgent" in data:
        src.user_agent = data["userAgent"]
    if "enabled" in data:
        src.enabled = data["enabled"]
    if "url" in data:
        url = data["url"]
        try:
            check_url(url)
        except SSRFError as exc:
            raise SourceSubscriptionError(exc.code, str(exc)) from exc
        src.source_url_hash = _hash_url(url)
        src.source_url_encrypted = encrypt_url(url)
        src.url_display = _make_display(url)

    db_session.commit()
    return src


def get_url(src: SourceSubscription) -> str:
    """Decrypt and return the original URL."""
    return decrypt_url(src.source_url_encrypted)
