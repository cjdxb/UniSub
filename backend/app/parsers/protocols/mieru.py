"""Parser for Mieru's official human-readable ``mierus://`` links."""
from urllib.parse import parse_qs, unquote, urlparse

from app.parsers.protocols.common import first_param


def parse_mieru(url: str) -> list[dict]:
    if url.startswith("mieru://"):
        raise ValueError(
            "Opaque mieru:// protobuf links are unsupported; use official mierus:// links"
        )
    if not url.startswith("mierus://"):
        raise ValueError("Not a mierus:// URL")

    parsed = urlparse(url)
    params = parse_qs(parsed.query, keep_blank_values=True)
    username = unquote(parsed.username or "")
    password = unquote(parsed.password or "")
    host = parsed.hostname or ""
    base_name = unquote(parsed.fragment) if parsed.fragment else "Mieru Node"
    ports = params.get("port", [])
    protocols = params.get("protocol", [])
    if not ports:
        raise ValueError("Mieru simple link has no port binding")
    if len(protocols) != len(ports):
        raise ValueError("Mieru simple link port/protocol counts differ")

    nodes = []
    for index, (port_value, transport) in enumerate(zip(ports, protocols), start=1):
        is_range = "-" in port_value
        primary_port = int(port_value.split("-", 1)[0])
        name = base_name if len(ports) == 1 else f"{base_name} {transport.upper()} {port_value}"
        raw = {
            "name": name,
            "type": "mieru",
            "server": host,
            "transport": transport.upper(),
            "username": username,
            "password": password,
        }
        if is_range:
            raw["port-range"] = port_value
        else:
            raw["port"] = primary_port

        for query_key, raw_key in (
            ("multiplexing", "multiplexing"),
            ("handshake-mode", "handshake-mode"),
            ("traffic-pattern", "traffic-pattern"),
        ):
            value = first_param(params, query_key)
            if value:
                raw[raw_key] = value

        nodes.append({
            "name": name,
            "type": "mieru",
            "server": host,
            "port": primary_port,
            "cipher": None,
            "password": password,
            "uuid": None,
            "tls": False,
            "sni": "",
            "network": transport.lower(),
            "ws_opts": {},
            "grpc_opts": {},
            "reality_opts": {},
            "raw": raw,
        })

    return nodes
