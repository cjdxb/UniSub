"""VMess (vmess://) protocol parser."""
import base64
import json
import logging
from urllib.parse import unquote

logger = logging.getLogger(__name__)


def parse_vmess(url: str) -> dict:
    """Parse a VMess URI (vmess://BASE64(json)) into a ProxyNode dict."""
    if not url.startswith("vmess://"):
        raise ValueError("Not a vmess:// URL")

    body = url[8:]  # strip vmess://
    # Remove fragment if present
    if "#" in body:
        body = body.split("#")[0]

    try:
        decoded = base64.b64decode(_pad(body)).decode("utf-8")
        data = json.loads(decoded)
    except Exception as exc:
        raise ValueError(f"Failed to decode vmess:// body: {exc}") from exc

    host = data.get("add", "")
    port = int(data.get("port", 0))
    uuid = data.get("id", "")
    name = data.get("ps", "VMess Node")
    network = data.get("net", "tcp")
    tls = data.get("tls", "") == "tls"
    sni = data.get("sni", "") or data.get("host", "")

    ws_opts = {}
    if network == "ws":
        ws_opts = {
            "path": data.get("path", "/"),
            "headers": {"Host": data.get("host", host)} if data.get("host") else {},
        }

    grpc_opts = {}
    if network == "grpc":
        grpc_opts = {"grpc-service-name": data.get("path", "")}

    raw = {
        "name": name,
        "type": "vmess",
        "server": host,
        "port": port,
        "uuid": uuid,
        "alterId": int(data.get("aid", 0)),
        "cipher": data.get("scy", "auto"),
        "tls": tls,
        "network": network,
    }
    if tls and sni:
        raw["servername"] = sni
    if network == "ws" and ws_opts:
        raw["ws-opts"] = ws_opts
    if network == "grpc" and grpc_opts:
        raw["grpc-opts"] = grpc_opts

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


def _pad(s: str) -> str:
    return s + "=" * ((-len(s)) % 4)
