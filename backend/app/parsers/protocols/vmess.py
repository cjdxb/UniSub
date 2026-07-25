"""VMess (vmess://) protocol parser."""
import base64
import json
import logging
from urllib.parse import parse_qs, unquote, urlparse

from app.parsers.protocols.common import (
    add_tls_fields,
    add_transport_fields,
    first_param,
)

logger = logging.getLogger(__name__)


def parse_vmess(url: str) -> dict:
    """Parse legacy Base64-JSON and standards-style VMess share links."""
    if not url.startswith("vmess://"):
        raise ValueError("Not a vmess:// URL")

    body = url[8:]  # strip vmess://
    if "@" in body:
        return _parse_standard_uri(url)

    try:
        encoded = body.split("#", 1)[0]
        try:
            decoded = base64.b64decode(_pad(encoded)).decode("utf-8")
        except Exception:
            decoded = base64.urlsafe_b64decode(_pad(encoded)).decode("utf-8")
        data = json.loads(decoded)
    except Exception as exc:
        raise ValueError(f"Failed to decode vmess:// body: {exc}") from exc

    host = data.get("add", "")
    port = int(data.get("port", 0))
    uuid = data.get("id", "")
    name = data.get("ps", "VMess Node")
    network = data.get("net", "tcp")
    security = data.get("tls", "") or data.get("security", "none")
    tls = security in {"tls", "reality"}
    sni = data.get("sni", "") or data.get("host", "")
    params = {
        key: [str(value)]
        for key, value in data.items()
        if value is not None and not isinstance(value, (dict, list))
    }

    raw = {
        "name": name,
        "type": "vmess",
        "server": host,
        "port": port,
        "uuid": uuid,
        "alterId": int(data.get("aid", 0)),
        "cipher": data.get("scy", "auto"),
    }
    add_tls_fields(
        raw,
        params,
        security=security,
        server_name=sni,
        fingerprint=str(data.get("fp", "")),
    )
    for source_key, target_key in (
        ("packetEncoding", "packet-encoding"),
        ("packet-encoding", "packet-encoding"),
        ("globalPadding", "global-padding"),
        ("authenticatedLength", "authenticated-length"),
    ):
        if source_key in data:
            raw[target_key] = data[source_key]
    network = add_transport_fields(
        raw,
        network,
        lambda key, default="": data.get(key, default),
    )
    ws_opts = raw.get("ws-opts", {})
    grpc_opts = raw.get("grpc-opts", {})

    return {
        "name": name,
        "type": "vmess",
        "server": host,
        "port": port,
        "cipher": data.get("scy", "auto"),
        "password": None,
        "uuid": uuid,
        "tls": tls,
        "sni": sni,
        "network": network,
        "ws_opts": ws_opts,
        "grpc_opts": grpc_opts,
        "reality_opts": {},
        "raw": raw,
    }


def _parse_standard_uri(url: str) -> dict:
    parsed = urlparse(url)
    params = parse_qs(parsed.query, keep_blank_values=True)
    uuid = unquote(parsed.username or "")
    host = parsed.hostname or ""
    port = parsed.port or 443
    name = unquote(parsed.fragment) if parsed.fragment else "VMess Node"

    def _p(key, default=""):
        return first_param(params, key, default=default)

    network = _p("type", "tcp")
    security = _p("security", "none")
    sni = first_param(params, "sni", "servername")
    raw = {
        "name": name,
        "type": "vmess",
        "server": host,
        "port": port,
        "uuid": uuid,
        "alterId": int(_p("alterId", "0") or 0),
        "cipher": _p("encryption", "auto"),
    }
    add_tls_fields(
        raw,
        params,
        security=security,
        server_name=sni,
        fingerprint=_p("fp", ""),
    )
    packet_encoding = first_param(params, "packetEncoding", "packet-encoding")
    if packet_encoding:
        raw["packet-encoding"] = packet_encoding
    network = add_transport_fields(raw, network, _p)

    return {
        "name": name,
        "type": "vmess",
        "server": host,
        "port": port,
        "cipher": raw["cipher"],
        "password": None,
        "uuid": uuid,
        "tls": raw.get("tls", False),
        "sni": sni,
        "network": network,
        "ws_opts": raw.get("ws-opts", {}),
        "grpc_opts": raw.get("grpc-opts", {}),
        "reality_opts": raw.get("reality-opts", {}),
        "raw": raw,
    }


def _pad(s: str) -> str:
    return s + "=" * ((-len(s)) % 4)
