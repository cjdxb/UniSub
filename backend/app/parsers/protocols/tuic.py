"""TUIC v4/v5 share-link parser."""
from urllib.parse import parse_qs, unquote, urlparse

from app.parsers.protocols.common import bool_param, csv_param, first_param


def parse_tuic(url: str) -> dict:
    if not url.startswith("tuic://"):
        raise ValueError("Not a tuic:// URL")

    parsed = urlparse(url)
    params = parse_qs(parsed.query, keep_blank_values=True)
    identity = unquote(parsed.username or "")
    password = unquote(parsed.password or "")
    host = parsed.hostname or ""
    port = parsed.port or 443
    name = unquote(parsed.fragment) if parsed.fragment else "TUIC Node"

    raw = {
        "name": name,
        "type": "tuic",
        "server": host,
        "port": port,
    }
    explicit_token = first_param(params, "token")
    if explicit_token or (identity and not password):
        raw["token"] = explicit_token or identity
    else:
        raw["uuid"] = identity
        raw["password"] = password

    for source_keys, target in (
        (("heartbeat", "heartbeat-interval"), "heartbeat-interval"),
        (("udp_relay_mode", "udp-relay-mode"), "udp-relay-mode"),
        (("congestion_control", "congestion-controller"), "congestion-controller"),
        (("request_timeout", "request-timeout"), "request-timeout"),
        (("max_udp_relay_packet_size", "max-udp-relay-packet-size"), "max-udp-relay-packet-size"),
        (("max_open_streams", "max-open-streams"), "max-open-streams"),
    ):
        value = first_param(params, *source_keys)
        if value:
            raw[target] = _number_or_string(value)

    for source_keys, target in (
        (("disable_sni", "disable-sni"), "disable-sni"),
        (("reduce_rtt", "reduce-rtt", "zero_rtt_handshake"), "reduce-rtt"),
        (("fast_open", "fast-open"), "fast-open"),
    ):
        if bool_param(params, *source_keys):
            raw[target] = True

    sni = first_param(params, "sni")
    if sni:
        raw["sni"] = sni
    alpn = csv_param(params, "alpn")
    if alpn:
        raw["alpn"] = alpn
    if bool_param(params, "allow_insecure", "insecure", "skip-cert-verify"):
        raw["skip-cert-verify"] = True

    return {
        "name": name,
        "type": "tuic",
        "server": host,
        "port": port,
        "cipher": None,
        "password": raw.get("password") or raw.get("token"),
        "uuid": raw.get("uuid"),
        "tls": True,
        "sni": sni,
        "network": "udp",
        "ws_opts": {},
        "grpc_opts": {},
        "reality_opts": {},
        "raw": raw,
    }


def _number_or_string(value: str):
    try:
        return int(value)
    except ValueError:
        return value
