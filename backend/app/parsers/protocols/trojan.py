"""Trojan (trojan://) protocol parser."""
import logging
from urllib.parse import urlparse, parse_qs, unquote

from app.parsers.protocols.common import (
    add_tls_fields,
    add_transport_fields,
    first_param,
)

logger = logging.getLogger(__name__)


def parse_trojan(url: str) -> dict:
    """Parse a Trojan URI into a ProxyNode dict."""
    if not url.startswith("trojan://"):
        raise ValueError("Not a trojan:// URL")

    parsed = urlparse(url)
    password = unquote(parsed.username or "")
    host = parsed.hostname or ""
    port = parsed.port or 443
    fragment = unquote(parsed.fragment) if parsed.fragment else "Trojan Node"
    params = parse_qs(parsed.query, keep_blank_values=True)

    def _p(key, default=""):
        return first_param(params, key, default=default)

    network = _p("type", "tcp")
    security = _p("security", "tls")
    sni = first_param(params, "sni", "servername")
    fp = _p("fp", "")

    raw = {
        "name": fragment,
        "type": "trojan",
        "server": host,
        "port": port,
        "password": password,
    }
    add_tls_fields(
        raw,
        params,
        security=security,
        server_name=sni,
        fingerprint=fp,
    )
    # Trojan always uses TLS, even when the URI omits security=tls.
    raw["tls"] = True
    if sni:
        raw["sni"] = sni
        raw.pop("servername", None)
    network = add_transport_fields(raw, network, _p)
    ws_opts = raw.get("ws-opts", {})
    grpc_opts = raw.get("grpc-opts", {})
    reality_opts = raw.get("reality-opts", {})

    return {
        "name": fragment,
        "type": "trojan",
        "server": host,
        "port": port,
        "cipher": None,
        "password": password,
        "uuid": None,
        "tls": True,
        "sni": sni,
        "network": network,
        "ws_opts": ws_opts,
        "grpc_opts": grpc_opts,
        "reality_opts": reality_opts,
        "raw": raw,
    }
