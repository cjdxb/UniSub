"""Parser for Sing-box JSON subscription format."""
import json
import logging

logger = logging.getLogger(__name__)

SUPPORTED_OUTBOUND_TYPES = {"shadowsocks", "vmess", "vless", "trojan"}

# Sing-box type → internal type
TYPE_MAP = {
    "shadowsocks": "ss",
    "vmess": "vmess",
    "vless": "vless",
    "trojan": "trojan",
}


def parse_singbox_json(data: bytes) -> list:
    """
    Parse a Sing-box JSON subscription.
    Returns a list of ProxyNode dicts.
    Raises ValueError if the format is invalid.
    """
    try:
        text = data.decode("utf-8", errors="ignore")
        config = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON parse error: {exc}") from exc

    if not isinstance(config, dict) or "outbounds" not in config:
        raise ValueError("Not a Sing-box JSON (missing 'outbounds' key)")

    outbounds = config.get("outbounds") or []
    nodes = []

    for ob in outbounds:
        if not isinstance(ob, dict):
            continue
        ob_type = ob.get("type", "")
        if ob_type not in SUPPORTED_OUTBOUND_TYPES:
            continue

        internal_type = TYPE_MAP[ob_type]
        name = ob.get("tag", "Unknown")
        server = ob.get("server", "")
        port = int(ob.get("server_port", 0))

        # TLS
        tls_cfg = ob.get("tls", {}) or {}
        tls = bool(tls_cfg.get("enabled", False))
        sni = tls_cfg.get("server_name", "")

        # Transport
        transport = ob.get("transport", {}) or {}
        network = transport.get("type", "tcp")

        ws_opts = {}
        if network == "ws":
            ws_opts = {
                "path": transport.get("path", "/"),
                "headers": transport.get("headers", {}),
            }

        grpc_opts = {}
        if network == "grpc":
            grpc_opts = {"grpc-service-name": transport.get("service_name", "")}

        # Build Clash-compatible raw dict
        raw = {
            "name": name,
            "type": internal_type,
            "server": server,
            "port": port,
            "tls": tls,
        }
        if internal_type == "ss":
            raw["cipher"] = ob.get("method", "")
            raw["password"] = ob.get("password", "")
        elif internal_type in ("vmess", "vless"):
            raw["uuid"] = ob.get("uuid", "")
            if internal_type == "vmess":
                raw["alterId"] = 0
                raw["cipher"] = "auto"
        elif internal_type == "trojan":
            raw["password"] = ob.get("password", "")

        if sni:
            raw["servername"] = sni
        if network not in ("tcp", ""):
            raw["network"] = network
        if ws_opts:
            raw["ws-opts"] = ws_opts
        if grpc_opts:
            raw["grpc-opts"] = grpc_opts

        node = {
            "name": name,
            "type": internal_type,
            "server": server,
            "port": port,
            "cipher": ob.get("method", "") if internal_type == "ss" else None,
            "password": ob.get("password", "") if internal_type in ("ss", "trojan") else None,
            "uuid": ob.get("uuid", "") if internal_type in ("vmess", "vless") else None,
            "tls": tls,
            "sni": sni,
            "network": network,
            "ws_opts": ws_opts,
            "grpc_opts": grpc_opts,
            "reality_opts": {},
            "raw": raw,
        }
        nodes.append(node)

    return nodes
