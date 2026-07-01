"""Shadowsocks (ss://) protocol parser."""
import base64
import logging
from urllib.parse import urlparse, unquote

logger = logging.getLogger(__name__)


def parse_ss(url: str) -> dict:
    """
    Parse a Shadowsocks URI into a ProxyNode dict.

    Supported formats:
      ss://BASE64(method:password)@host:port#name
      ss://BASE64(method:password@host:port)#name
    """
    raw_url = url
    if not url.startswith("ss://"):
        raise ValueError("Not a ss:// URL")

    fragment = ""
    if "#" in url:
        url, fragment = url.rsplit("#", 1)
    name = unquote(fragment) if fragment else "SS Node"

    body = url[5:]  # strip ss://

    # Try SIP002 format: method:password@host:port
    parsed = urlparse("ss://" + body)
    if parsed.hostname and parsed.port:
        user_info = parsed.username or ""
        password = parsed.password or ""
        if user_info and not password:
            # user_info may be base64(method:password)
            try:
                decoded = base64.b64decode(_pad(user_info)).decode()
                if ":" in decoded:
                    method, password = decoded.split(":", 1)
                else:
                    method = decoded
                    password = ""
            except Exception:
                method = user_info
                password = ""
        else:
            method = user_info
        host = parsed.hostname
        port = parsed.port
    else:
        # Legacy: ss://BASE64(method:password@host:port)
        try:
            decoded = base64.b64decode(_pad(body)).decode()
        except Exception as exc:
            raise ValueError(f"Failed to decode ss:// body: {exc}") from exc

        if "@" not in decoded:
            raise ValueError("Invalid ss:// legacy format (no '@')")
        user_part, host_part = decoded.rsplit("@", 1)
        method, password = user_part.split(":", 1)
        if ":" in host_part:
            host, port_str = host_part.rsplit(":", 1)
            port = int(port_str)
        else:
            raise ValueError("Cannot determine port from ss:// legacy format")

    return {
        "name": name,
        "type": "ss",
        "server": host,
        "port": int(port),
        "cipher": method,
        "password": password,
        "uuid": None,
        "tls": False,
        "sni": None,
        "network": "tcp",
        "ws_opts": {},
        "grpc_opts": {},
        "reality_opts": {},
        "raw": {
            "name": name,
            "type": "ss",
            "server": host,
            "port": int(port),
            "cipher": method,
            "password": password,
        },
    }


def _pad(s: str) -> str:
    """Add base64 padding."""
    return s + "=" * ((-len(s)) % 4)
