"""Trojan (trojan://) protocol parser."""
import logging
from urllib.parse import urlparse, parse_qs, unquote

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
    params = parse_qs(parsed.query)

    def _p(key, default=""):
        vals = params.get(key, [])
        return vals[0] if vals else default

    network = _p("type", "tcp")
    sni = _p("sni", "")
    fp = _p("fp", "")

    ws_opts = {}
    if network == "ws":
        ws_opts = {
            "path": _p("path", "/"),
            "headers": {"Host": _p("host", host)},
        }

    grpc_opts = {}
    if network == "grpc":
        grpc_opts = {"grpc-service-name": _p("serviceName", "")}

    raw = {
        "name": fragment,
        "type": "trojan",
        "server": host,
        "port": port,
        "password": password,
        "tls": True,
    }
    if sni:
        raw["sni"] = sni
    if fp:
        raw["client-fingerprint"] = fp
    if network == "ws" and ws_opts:
        raw["network"] = "ws"
        raw["ws-opts"] = ws_opts
    if network == "grpc" and grpc_opts:
        raw["network"] = "grpc"
        raw["grpc-opts"] = grpc_opts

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
        "reality_opts": {},
        "raw": raw,
    }
