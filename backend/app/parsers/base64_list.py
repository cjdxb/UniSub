"""Parser for Base64-encoded proxy URL lists."""
import base64
import logging

from app.parsers.detector import parse_proxy_url_list

logger = logging.getLogger(__name__)


def _pad(s: str) -> str:
    return s + "=" * ((-len(s)) % 4)


def parse_base64_list(data: bytes) -> list:
    """
    Attempt to Base64-decode the bytes and parse the result as a proxy URL list.
    Returns a list of ProxyNode dicts.
    Raises ValueError if decoding or parsing fails.
    """
    text = data.decode("utf-8", errors="ignore").strip()
    # Remove whitespace that can appear in multi-line base64
    text_clean = text.replace("\n", "").replace("\r", "").replace(" ", "")

    try:
        # Try standard base64 first, then URL-safe base64
        try:
            decoded = base64.b64decode(_pad(text_clean)).decode("utf-8", errors="ignore")
        except Exception:
            decoded = base64.urlsafe_b64decode(_pad(text_clean)).decode("utf-8", errors="ignore")
    except Exception as exc:
        raise ValueError(f"Base64 decode failed: {exc}") from exc

    lines = [ln.strip() for ln in decoded.splitlines() if ln.strip()]
    if not lines:
        raise ValueError("Empty content after Base64 decode")

    return parse_proxy_url_list(lines)
