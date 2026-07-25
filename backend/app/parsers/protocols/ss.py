"""Shadowsocks (ss://) protocol parser."""
import base64
import logging
from urllib.parse import parse_qs, unquote, urlparse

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
    params = {}

    # Try SIP002 format: method:password@host:port
    parsed = urlparse("ss://" + body)
    if parsed.hostname and parsed.port:
        params = parse_qs(parsed.query, keep_blank_values=True)
        user_info = unquote(parsed.username or "")
        password = unquote(parsed.password or "")
        if user_info and not password:
            # user_info may be base64(method:password)
            try:
                decoded = _decode_base64(user_info)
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
            decoded = _decode_base64(body)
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

    raw = {
        "name": name,
        "type": "ss",
        "server": host,
        "port": int(port),
        "cipher": method,
        "password": password,
    }
    plugin_values = params.get("plugin") or []
    if plugin_values and plugin_values[0]:
        plugin, plugin_opts = _parse_plugin(plugin_values[0])
        raw["plugin"] = plugin
        if plugin_opts:
            raw["plugin-opts"] = plugin_opts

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
        "raw": raw,
    }


def _pad(s: str) -> str:
    """Add base64 padding."""
    return s + "=" * ((-len(s)) % 4)


def _decode_base64(value: str) -> str:
    try:
        return base64.b64decode(_pad(value)).decode()
    except Exception:
        return base64.urlsafe_b64decode(_pad(value)).decode()


def _parse_plugin(value: str) -> tuple[str, dict]:
    """Convert SIP002 plugin arguments to Mihomo's plugin fields."""
    parts = [part for part in value.split(";") if part]
    executable = parts[0] if parts else ""
    flags = {}
    for part in parts[1:]:
        if "=" in part:
            key, option = part.split("=", 1)
            flags[key] = option
        else:
            flags[part] = True

    if executable in {"obfs-local", "simple-obfs"}:
        opts = {}
        if flags.get("obfs"):
            opts["mode"] = flags["obfs"]
        if flags.get("obfs-host"):
            opts["host"] = flags["obfs-host"]
        return "obfs", opts

    if executable == "v2ray-plugin":
        opts = {"mode": "websocket"}
        for key in ("host", "path", "mux", "tls"):
            if key in flags:
                opts[key] = flags[key]
        return executable, opts

    return executable, flags
