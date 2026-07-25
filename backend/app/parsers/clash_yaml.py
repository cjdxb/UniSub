"""Parser for Clash/Mihomo YAML subscription format."""
import logging

import yaml

logger = logging.getLogger(__name__)

# Supported proxy types in Clash/Mihomo format
SUPPORTED_TYPES = {
    "ss",
    "vmess",
    "vless",
    "trojan",
    "ssr",
    "anytls",
    "hysteria",
    "hysteria2",
    "tuic",
    "mieru",
}
TLS_BY_DEFAULT = {"trojan", "anytls", "hysteria", "hysteria2", "tuic"}


def parse_clash_yaml(data: bytes) -> list:
    """
    Parse a Clash/Mihomo YAML subscription.
    Returns a list of ProxyNode dicts.
    Raises ValueError if the format is invalid.
    """
    try:
        text = data.decode("utf-8", errors="ignore")
        config = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ValueError(f"YAML parse error: {exc}") from exc

    if not isinstance(config, dict) or "proxies" not in config:
        raise ValueError("Not a Clash YAML (missing 'proxies' key)")

    proxies = config.get("proxies") or []
    if not isinstance(proxies, list):
        raise ValueError("'proxies' must be a list")

    nodes = []
    for proxy in proxies:
        if not isinstance(proxy, dict):
            continue
        ptype = str(proxy.get("type", "")).lower()
        if ptype not in SUPPORTED_TYPES:
            logger.debug("Skipping unsupported proxy type: %s", ptype)
            continue

        name = proxy.get("name", "Unknown")
        server = proxy.get("server", "")
        port = int(proxy.get("port") or 0)
        tls = bool(
            proxy.get("tls", False)
            or proxy.get("reality-opts")
            or ptype in TLS_BY_DEFAULT
        )
        sni = proxy.get("sni", "") or proxy.get("servername", "")
        network = proxy.get("network", "tcp")

        node = {
            "name": name,
            "type": ptype,
            "server": server,
            "port": port,
            "cipher": proxy.get("cipher", ""),
            "password": (
                proxy.get("password", "")
                or proxy.get("auth-str", "")
                or proxy.get("token", "")
            ),
            "uuid": proxy.get("uuid", ""),
            "tls": tls,
            "sni": sni,
            "network": network,
            "ws_opts": proxy.get("ws-opts", {}),
            "grpc_opts": proxy.get("grpc-opts", {}),
            "reality_opts": proxy.get("reality-opts", {}),
            "raw": proxy,  # preserve all original fields for re-emission
        }
        nodes.append(node)

    return nodes
