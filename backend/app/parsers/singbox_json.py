"""Parser for Sing-Box JSON subscription format."""
from __future__ import annotations

import copy
import json
import logging
import re

logger = logging.getLogger(__name__)

SUPPORTED_OUTBOUND_TYPES = {
    "shadowsocks",
    "vmess",
    "vless",
    "trojan",
    "anytls",
    "hysteria",
    "hysteria2",
    "tuic",
}

TYPE_MAP = {
    "shadowsocks": "ss",
    "vmess": "vmess",
    "vless": "vless",
    "trojan": "trojan",
    "anytls": "anytls",
    "hysteria": "hysteria",
    "hysteria2": "hysteria2",
    "tuic": "tuic",
}

TLS_BY_DEFAULT = {"trojan", "anytls", "hysteria", "hysteria2", "tuic"}


def parse_singbox_json(data: bytes) -> list:
    """
    Parse Sing-Box outbounds into the internal node shape.

    The original outbound is retained in ``sing_box_raw`` so Sing-Box to
    Sing-Box conversions do not discard newly added or implementation-specific
    fields that UniSub does not need to interpret.
    """
    try:
        config = json.loads(data.decode("utf-8", errors="ignore"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON parse error: {exc}") from exc

    if not isinstance(config, dict) or "outbounds" not in config:
        raise ValueError("Not a Sing-box JSON (missing 'outbounds' key)")

    nodes = []
    for outbound in config.get("outbounds") or []:
        if not isinstance(outbound, dict):
            continue
        sing_type = outbound.get("type", "")
        if sing_type not in SUPPORTED_OUTBOUND_TYPES:
            continue

        node_type = TYPE_MAP[sing_type]
        name = outbound.get("tag", "Unknown")
        server = outbound.get("server", "")
        port = int(outbound.get("server_port") or 0)
        tls_cfg = outbound.get("tls") or {}
        tls_enabled = bool(tls_cfg.get("enabled", False) or node_type in TLS_BY_DEFAULT)
        sni = tls_cfg.get("server_name", "")

        raw = {
            "name": name,
            "type": node_type,
            "server": server,
            "port": port,
        }
        _copy_protocol_fields(outbound, raw, node_type)
        _copy_tls_fields(tls_cfg, raw, node_type)
        network, ws_opts, grpc_opts = _copy_transport_fields(outbound, raw)

        password = (
            outbound.get("password")
            or outbound.get("auth_str")
            or outbound.get("token")
        )
        uuid = outbound.get("uuid") if node_type in {"vmess", "vless", "tuic"} else None
        nodes.append({
            "name": name,
            "type": node_type,
            "server": server,
            "port": port,
            "cipher": (
                outbound.get("method", "")
                if node_type == "ss"
                else outbound.get("security") if node_type == "vmess" else None
            ),
            "password": password,
            "uuid": uuid,
            "tls": tls_enabled,
            "sni": sni,
            "network": network,
            "ws_opts": ws_opts,
            "grpc_opts": grpc_opts,
            "reality_opts": raw.get("reality-opts", {}),
            "raw": raw,
            "sing_box_raw": copy.deepcopy(outbound),
        })

    return nodes


def _copy_protocol_fields(outbound: dict, raw: dict, node_type: str) -> None:
    if node_type == "ss":
        raw["cipher"] = outbound.get("method", "")
        raw["password"] = outbound.get("password", "")
        if outbound.get("plugin"):
            raw["plugin"] = _mihomo_plugin_name(outbound["plugin"])
            plugin_opts = _parse_plugin_opts(
                outbound["plugin"], outbound.get("plugin_opts", "")
            )
            if plugin_opts:
                raw["plugin-opts"] = plugin_opts
        return

    if node_type in {"vmess", "vless"}:
        raw["uuid"] = outbound.get("uuid", "")
        if node_type == "vmess":
            raw["alterId"] = int(outbound.get("alter_id", 0) or 0)
            raw["cipher"] = outbound.get("security", "auto")
            if "global_padding" in outbound:
                raw["global-padding"] = outbound["global_padding"]
            if "authenticated_length" in outbound:
                raw["authenticated-length"] = outbound["authenticated_length"]
        elif outbound.get("flow"):
            raw["flow"] = outbound["flow"]
        if outbound.get("packet_encoding"):
            raw["packet-encoding"] = outbound["packet_encoding"]
        return

    if node_type in {"trojan", "anytls"}:
        raw["password"] = outbound.get("password", "")
        if node_type == "anytls":
            _copy_keys(
                outbound,
                raw,
                {
                    "idle_session_check_interval": "idle-session-check-interval",
                    "idle_session_timeout": "idle-session-timeout",
                    "min_idle_session": "min-idle-session",
                },
            )
            for key in (
                "idle-session-check-interval",
                "idle-session-timeout",
            ):
                if key in raw:
                    raw[key] = _duration_seconds(raw[key])
        return

    if node_type == "hysteria":
        raw["auth-str"] = outbound.get("auth_str", "")
        _copy_keys(
            outbound,
            raw,
            {
                "up_mbps": "up",
                "down_mbps": "down",
                "obfs": "obfs",
                "recv_window_conn": "recv-window-conn",
                "recv_window": "recv-window",
                "disable_mtu_discovery": "disable_mtu_discovery",
            },
        )
        return

    if node_type == "hysteria2":
        raw["password"] = outbound.get("password", "")
        server_ports = outbound.get("server_ports")
        if isinstance(server_ports, list) and server_ports:
            raw["ports"] = ",".join(
                str(value).replace(":", "-", 1) for value in server_ports
            )
        if outbound.get("hop_interval"):
            raw["hop-interval"] = _duration_seconds(outbound["hop_interval"])
        _copy_keys(
            outbound,
            raw,
            {
                "up_mbps": "up",
                "down_mbps": "down",
                "bbr_profile": "bbr-profile",
            },
        )
        obfs = outbound.get("obfs") or {}
        if obfs.get("type"):
            raw["obfs"] = obfs["type"]
        if obfs.get("password"):
            raw["obfs-password"] = obfs["password"]
        if obfs.get("min_packet_size"):
            raw["obfs-min-packet-size"] = obfs["min_packet_size"]
        if obfs.get("max_packet_size"):
            raw["obfs-max-packet-size"] = obfs["max_packet_size"]
        return

    if node_type == "tuic":
        raw["uuid"] = outbound.get("uuid", "")
        raw["password"] = outbound.get("password", "")
        _copy_keys(
            outbound,
            raw,
            {
                "congestion_control": "congestion-controller",
                "udp_relay_mode": "udp-relay-mode",
                "zero_rtt_handshake": "reduce-rtt",
                "heartbeat": "heartbeat-interval",
            },
        )
        if "heartbeat-interval" in raw:
            raw["heartbeat-interval"] = _duration_milliseconds(
                raw["heartbeat-interval"]
            )


def _copy_tls_fields(tls: dict, raw: dict, node_type: str) -> None:
    if not tls and node_type not in TLS_BY_DEFAULT:
        raw["tls"] = False
        return

    if node_type not in TLS_BY_DEFAULT:
        raw["tls"] = bool(tls.get("enabled", True))
    sni = tls.get("server_name", "")
    if sni:
        raw["sni" if node_type in TLS_BY_DEFAULT else "servername"] = sni
    if tls.get("insecure"):
        raw["skip-cert-verify"] = True
    if tls.get("alpn"):
        raw["alpn"] = copy.deepcopy(tls["alpn"])
    fingerprints = tls.get("certificate_public_key_sha256")
    if isinstance(fingerprints, list) and fingerprints:
        raw["fingerprint"] = fingerprints[0]

    utls = tls.get("utls") or {}
    if utls.get("enabled") and utls.get("fingerprint"):
        raw["client-fingerprint"] = utls["fingerprint"]

    reality = tls.get("reality") or {}
    if reality.get("enabled"):
        raw["reality-opts"] = {
            "public-key": reality.get("public_key", ""),
            "short-id": reality.get("short_id", ""),
        }

    ech = tls.get("ech") or {}
    if ech.get("enabled"):
        raw["ech-opts"] = {
            "enable": True,
            "config": copy.deepcopy(ech.get("config", [])),
        }
        if ech.get("query_server_name"):
            raw["ech-opts"]["query-server-name"] = ech["query_server_name"]


def _copy_transport_fields(outbound: dict, raw: dict) -> tuple[str, dict, dict]:
    transport = outbound.get("transport") or {}
    network = transport.get("type", "tcp")
    ws_opts = {}
    grpc_opts = {}

    if network == "ws":
        ws_opts = {
            "path": transport.get("path", "/"),
            "headers": copy.deepcopy(transport.get("headers", {})),
        }
        if transport.get("max_early_data"):
            ws_opts["max-early-data"] = transport["max_early_data"]
        if transport.get("early_data_header_name"):
            ws_opts["early-data-header-name"] = transport["early_data_header_name"]
        raw["ws-opts"] = ws_opts
    elif network == "grpc":
        grpc_opts = {"grpc-service-name": transport.get("service_name", "")}
        raw["grpc-opts"] = grpc_opts
    elif network == "http":
        hosts = transport.get("host") or []
        if isinstance(hosts, str):
            hosts = [hosts]
        raw["h2-opts"] = {
            "path": transport.get("path", "/"),
            "host": copy.deepcopy(hosts),
        }
        network = "h2"
    elif network == "httpupgrade":
        raw["ws-opts"] = {
            "path": transport.get("path", "/"),
            "headers": (
                {"Host": transport["host"]} if transport.get("host") else {}
            ),
            "v2ray-http-upgrade": True,
        }
        network = "ws"

    if transport:
        raw["network"] = network
    return network, ws_opts, grpc_opts


def _copy_keys(source: dict, target: dict, mapping: dict[str, str]) -> None:
    for source_key, target_key in mapping.items():
        if source_key in source and source[source_key] not in (None, ""):
            target[target_key] = copy.deepcopy(source[source_key])


def _duration_seconds(value):
    if isinstance(value, (int, float)):
        return value
    match = re.fullmatch(r"(\d+(?:\.\d+)?)s", str(value).strip())
    if match:
        number = float(match.group(1))
        return int(number) if number.is_integer() else number
    return value


def _duration_milliseconds(value):
    if isinstance(value, (int, float)):
        return value
    text = str(value).strip()
    match = re.fullmatch(r"(\d+(?:\.\d+)?)(ms|s)", text)
    if not match:
        return value
    number = float(match.group(1))
    milliseconds = number if match.group(2) == "ms" else number * 1000
    return int(milliseconds) if milliseconds.is_integer() else milliseconds


def _mihomo_plugin_name(plugin: str) -> str:
    return "obfs" if plugin in {"obfs-local", "simple-obfs"} else plugin


def _parse_plugin_opts(plugin: str, value: str) -> dict:
    flags = {}
    for part in str(value).split(";"):
        if not part:
            continue
        if "=" in part:
            key, option = part.split("=", 1)
            flags[key] = option
        else:
            flags[part] = True
    if plugin in {"obfs-local", "simple-obfs"}:
        result = {}
        if flags.get("obfs"):
            result["mode"] = flags["obfs"]
        if flags.get("obfs-host"):
            result["host"] = flags["obfs-host"]
        return result
    if plugin == "v2ray-plugin":
        return {"mode": "websocket", **flags}
    return flags
