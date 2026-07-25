"""AnyTLS share-link parser."""
from urllib.parse import parse_qs, unquote, urlparse

from app.parsers.protocols.common import (
    add_tls_fields,
    first_param,
)


def parse_anytls(url: str) -> dict:
    if not url.startswith("anytls://"):
        raise ValueError("Not an anytls:// URL")

    parsed = urlparse(url)
    params = parse_qs(parsed.query, keep_blank_values=True)
    password = unquote(parsed.username or "")
    host = parsed.hostname or ""
    port = parsed.port or 443
    name = unquote(parsed.fragment) if parsed.fragment else "AnyTLS Node"
    sni = first_param(params, "sni", "peer")

    raw = {
        "name": name,
        "type": "anytls",
        "server": host,
        "port": port,
        "password": password,
        "udp": True,
    }
    add_tls_fields(
        raw,
        params,
        security="tls",
        server_name=sni,
        fingerprint=first_param(params, "fp"),
    )
    raw.pop("tls", None)
    if sni:
        raw["sni"] = sni
        raw.pop("servername", None)

    for query_key, raw_key in (
        ("idle-session-check-interval", "idle-session-check-interval"),
        ("idle_session_check_interval", "idle-session-check-interval"),
        ("idle-session-timeout", "idle-session-timeout"),
        ("idle_session_timeout", "idle-session-timeout"),
        ("min-idle-session", "min-idle-session"),
        ("min_idle_session", "min-idle-session"),
    ):
        value = first_param(params, query_key)
        if value:
            raw[raw_key] = _number_or_string(value)

    return _node(raw, sni)


def _number_or_string(value: str):
    try:
        return int(value)
    except ValueError:
        return value


def _node(raw: dict, sni: str) -> dict:
    return {
        "name": raw["name"],
        "type": "anytls",
        "server": raw["server"],
        "port": raw["port"],
        "cipher": None,
        "password": raw["password"],
        "uuid": None,
        "tls": True,
        "sni": sni,
        "network": "tcp",
        "ws_opts": {},
        "grpc_opts": {},
        "reality_opts": {},
        "raw": raw,
    }
