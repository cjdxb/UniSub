"""Safe HTTP fetcher with SSRF protection, size limits, and redirect checking."""
import logging

import httpx

from app.errors import ErrorCode
from app.services.ssrf_guard import SSRFError, check_url

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 15
DEFAULT_MAX_SIZE_MB = 5
DEFAULT_MAX_REDIRECTS = 5


class FetchError(Exception):
    """Raised when a fetch operation fails."""
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def fetch_url(
    url: str,
    *,
    user_agent: str = None,
    timeout: float = None,
    max_size_mb: float = None,
    max_redirects: int = DEFAULT_MAX_REDIRECTS,
) -> bytes:
    """
    Fetch a URL safely:
    - SSRF check before and after every redirect
    - Configurable timeout and size limit
    - Custom user-agent support
    """
    if timeout is None:
        timeout = _get_system_timeout()
    if max_size_mb is None:
        max_size_mb = _get_system_max_size()

    max_bytes = int(max_size_mb * 1024 * 1024)

    # Pre-flight SSRF check
    try:
        check_url(url)
    except SSRFError as exc:
        raise FetchError(exc.code, str(exc)) from exc

    headers = {}
    if user_agent:
        headers["User-Agent"] = user_agent

    try:
        with httpx.Client(
            follow_redirects=False,
            timeout=timeout,
            headers=headers,
        ) as client:
            redirects = 0
            current_url = url

            while True:
                resp = client.get(current_url)

                if resp.is_redirect:
                    if redirects >= max_redirects:
                        raise FetchError(
                            ErrorCode.FETCH_FAILED,
                            f"Too many redirects (max {max_redirects})",
                        )
                    next_url = resp.headers.get("location", "")
                    # Re-check SSRF after redirect
                    try:
                        check_url(next_url)
                    except SSRFError as exc:
                        raise FetchError(exc.code, str(exc)) from exc
                    current_url = next_url
                    redirects += 1
                    continue

                resp.raise_for_status()

                # Size check via Content-Length header first
                content_length = resp.headers.get("content-length")
                if content_length and int(content_length) > max_bytes:
                    raise FetchError(
                        ErrorCode.FETCH_TOO_LARGE,
                        f"Response too large: {content_length} bytes (max {max_bytes})",
                    )

                # Read content with size guard
                content = resp.content
                if len(content) > max_bytes:
                    raise FetchError(
                        ErrorCode.FETCH_TOO_LARGE,
                        f"Response too large: {len(content)} bytes (max {max_bytes})",
                    )

                return content

    except FetchError:
        raise
    except httpx.TimeoutException as exc:
        raise FetchError(ErrorCode.FETCH_TIMEOUT, f"Request timed out: {exc}") from exc
    except httpx.HTTPStatusError as exc:
        raise FetchError(
            ErrorCode.FETCH_FAILED, f"HTTP {exc.response.status_code}"
        ) from exc
    except httpx.RequestError as exc:
        raise FetchError(ErrorCode.FETCH_FAILED, f"Request failed: {exc}") from exc


def _get_system_timeout() -> float:
    """Return the system-configured timeout, falling back to the default."""
    try:
        from app.services.setup_service import get_config_value
        return float(get_config_value("request_timeout_seconds", DEFAULT_TIMEOUT))
    except Exception:
        return DEFAULT_TIMEOUT


def _get_system_max_size() -> float:
    """Return the system-configured max response size in MB."""
    try:
        from app.services.setup_service import get_config_value
        return float(get_config_value("max_subscription_size_mb", DEFAULT_MAX_SIZE_MB))
    except Exception:
        return DEFAULT_MAX_SIZE_MB
