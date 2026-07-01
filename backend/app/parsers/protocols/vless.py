"""VLESS (vless://) protocol parser."""
import logging
from urllib.parse import urlparse, parse_qs, unquote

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
    params = parse_qs(parsed.query)

    def _p(key, default=""):
        vals = params.get(key, [])
        return vals[0] if vals else default

    network = _p("type", "tcp")
    tls_str = _p("security", "none")
    tls = tls_str in ("tls", "reality")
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

    reality_opts = {}
    if tls_str == "reality":
        reality_opts = {
            "public-key": _p("pbk", ""),
            "short-id": _p("sid", ""),
        }

    raw = {
        "name": fragment,
        "type": "vless",
        "server": host,
        "port": port,
        "uuid": uuid,
        "tls": tls,
        "network": network,
    }
    if sni:
        raw["servername"] = sni
    if fp:
        raw["client-fingerprint"] = fp
    if network == "ws" and ws_opts:
        raw["ws-opts"] = ws_opts
    if network == "grpc" and grpc_opts:
        raw["grpc-opts"] = grpc_opts
    if reality_opts:
        raw["reality-opts"] = reality_opts
        raw["tls"] = True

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
