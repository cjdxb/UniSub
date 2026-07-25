"""Hysteria v1 and Hysteria2 share-link parsers."""
from urllib.parse import parse_qs, unquote, urlparse

from app.parsers.protocols.common import (
    bool_param,
    csv_param,
    first_param,
    port_spec,
)


def parse_hysteria(url: str) -> dict:
    scheme = url.split("://", 1)[0].lower()
    if scheme not in {"hysteria", "hy", "hysteria2", "hy2"}:
        raise ValueError("Not a Hysteria share URL")

    parsed = urlparse(url)
    params = parse_qs(parsed.query, keep_blank_values=True)
    host = parsed.hostname or ""
    port, ports = port_spec(parsed)
    name = unquote(parsed.fragment) if parsed.fragment else (
        "Hysteria2 Node" if scheme in {"hysteria2", "hy2"} else "Hysteria Node"
    )

    if scheme in {"hysteria2", "hy2"}:
        password = unquote(parsed.username or "")
        if parsed.password is not None:
            password = f"{password}:{unquote(parsed.password)}"
        raw = {
            "name": name,
            "type": "hysteria2",
            "server": host,
            "port": port,
            "password": password,
        }
        if ports:
            raw["ports"] = ports
        _copy_first(params, raw, "hop-interval", "hop_interval")
        _copy_first(params, raw, "up", "upmbps", target="up")
        _copy_first(params, raw, "down", "downmbps", target="down")
        _copy_first(params, raw, "obfs")
        _copy_first(params, raw, "obfs-password", "obfsPassword")
        _copy_first(params, raw, "obfs-min-packet-size")
        _copy_first(params, raw, "obfs-max-packet-size")
        node_type = "hysteria2"
    else:
        auth = (
            first_param(params, "auth", "auth-str", "auth_str")
            or unquote(parsed.username or "")
        )
        raw = {
            "name": name,
            "type": "hysteria",
            "server": host,
            "port": port,
            "auth-str": auth,
        }
        if ports:
            raw["ports"] = ports
        _copy_first(params, raw, "protocol", default="udp")
        _copy_first(params, raw, "up", "upmbps", target="up")
        _copy_first(params, raw, "down", "downmbps", target="down")
        _copy_first(params, raw, "obfs", "obfsParam")
        _copy_first(params, raw, "recv-window-conn", "recv_window_conn")
        _copy_first(params, raw, "recv-window", "recv_window")
        if bool_param(params, "disable_mtu_discovery", "disable-mtu-discovery"):
            raw["disable_mtu_discovery"] = True
        node_type = "hysteria"

    sni = first_param(params, "sni", "peer")
    if sni:
        raw["sni"] = sni
    alpn = csv_param(params, "alpn")
    if alpn:
        raw["alpn"] = alpn
    if bool_param(params, "insecure", "allowInsecure", "skip-cert-verify"):
        raw["skip-cert-verify"] = True
    fingerprint = first_param(params, "pinSHA256", "fingerprint")
    if fingerprint:
        raw["fingerprint"] = fingerprint

    return {
        "name": name,
        "type": node_type,
        "server": host,
        "port": port,
        "cipher": None,
        "password": raw.get("password") or raw.get("auth-str"),
        "uuid": None,
        "tls": True,
        "sni": sni,
        "network": "udp",
        "ws_opts": {},
        "grpc_opts": {},
        "reality_opts": {},
        "raw": raw,
    }


def _copy_first(
    params: dict[str, list[str]],
    raw: dict,
    *keys: str,
    target: str | None = None,
    default: str = "",
) -> None:
    value = first_param(params, *keys, default=default)
    if value != "":
        raw[target or keys[0]] = value
