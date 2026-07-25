"""VLESS (vless://) protocol parser."""
import logging
from urllib.parse import urlparse, parse_qs, unquote

from app.parsers.protocols.common import (
    add_tls_fields,
    add_transport_fields,
    first_param,
)

logger = logging.getLogger(__name__)


def parse_vless(url: str) -> dict:
    """Parse a VLESS URI into a ProxyNode dict."""
    if not url.startswith("vless://"):
        raise ValueError("Not a vless:// URL")

    parsed = urlparse(url)
    uuid = parsed.username or ""
    host = parsed.hostname or ""
    port = parsed.port or 443
    fragment = unquote(parsed.fragment) if parsed.fragment else "VLESS Node"
    params = parse_qs(parsed.query, keep_blank_values=True)

    def _p(key, default=""):
        return first_param(params, key, default=default)

    network = _p("type", "tcp")
    tls_str = _p("security", "none")
    tls = tls_str in ("tls", "xtls", "reality")
    sni = first_param(params, "sni", "servername")
    fp = _p("fp", "")

    raw = {
        "name": fragment,
        "type": "vless",
        "server": host,
        "port": port,
        "uuid": uuid,
    }
    encryption = _p("encryption", "")
    if encryption:
        raw["encryption"] = encryption
    flow = _p("flow", "")
    if flow:
        raw["flow"] = flow
    packet_encoding = first_param(params, "packetEncoding", "packet-encoding")
    if packet_encoding:
        raw["packet-encoding"] = packet_encoding

    add_tls_fields(
        raw,
        params,
        security=tls_str,
        server_name=sni,
        fingerprint=fp,
    )
    network = add_transport_fields(raw, network, _p)
    ws_opts = raw.get("ws-opts", {})
    grpc_opts = raw.get("grpc-opts", {})
    reality_opts = raw.get("reality-opts", {})

    return {
        "name": fragment,
        "type": "vless",
        "server": host,
        "port": port,
        "cipher": None,
        "password": None,
        "uuid": uuid,
        "tls": tls,
        "sni": sni,
        "network": network,
        "ws_opts": ws_opts,
        "grpc_opts": grpc_opts,
        "reality_opts": reality_opts,
        "raw": raw,
    }
