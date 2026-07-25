"""Subscription format detector and dispatcher."""
import json
import logging

import yaml

from app.errors import ErrorCode

logger = logging.getLogger(__name__)

PROXY_SCHEMES = (
    "ss://",
    "vmess://",
    "vless://",
    "trojan://",
    "anytls://",
    "hysteria://",
    "hy://",
    "hysteria2://",
    "hy2://",
    "tuic://",
    "mieru://",
    "mierus://",
)


def parse_proxy_url_list(lines: list) -> list:
    """Parse a list of proxy URL strings and return a list of ProxyNode dicts."""
    from app.parsers.protocols.ss import parse_ss
    from app.parsers.protocols.vmess import parse_vmess
    from app.parsers.protocols.vless import parse_vless
    from app.parsers.protocols.trojan import parse_trojan
    from app.parsers.protocols.anytls import parse_anytls
    from app.parsers.protocols.hysteria import parse_hysteria
    from app.parsers.protocols.tuic import parse_tuic
    from app.parsers.protocols.mieru import parse_mieru

    parsers = {
        "ss://": parse_ss,
        "vmess://": parse_vmess,
        "vless://": parse_vless,
        "trojan://": parse_trojan,
        "anytls://": parse_anytls,
        "hysteria://": parse_hysteria,
        "hy://": parse_hysteria,
        "hysteria2://": parse_hysteria,
        "hy2://": parse_hysteria,
        "tuic://": parse_tuic,
        "mieru://": parse_mieru,
        "mierus://": parse_mieru,
    }

    nodes = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        matched = False
        for scheme, parser in parsers.items():
            if line.startswith(scheme):
                try:
                    parsed = parser(line)
                    if isinstance(parsed, list):
                        nodes.extend(parsed)
                    else:
                        nodes.append(parsed)
                except Exception as exc:
                    logger.warning("Failed to parse %s...: %s", line[:40], exc)
                matched = True
                break
        if not matched:
            logger.debug("Skipping unknown proxy URL: %s", line[:40])

    return nodes


def detect_and_parse(data: bytes) -> list:
    """
    Detect the subscription format and parse nodes.

    Detection order:
    1. YAML with 'proxies' key  → Clash/Mihomo
    2. JSON with 'outbounds' key → Sing-box
    3. Plain proxy URL lines
    4. Base64-decoded proxy URL lines

    Returns a list of ProxyNode dicts.
    Raises a dict with 'code' on failure (for structured error reporting).
    """
    from app.parsers.clash_yaml import parse_clash_yaml
    from app.parsers.singbox_json import parse_singbox_json
    from app.parsers.base64_list import parse_base64_list

    text = data.decode("utf-8", errors="ignore").strip()

    # 1. Try Clash YAML
    try:
        parsed = yaml.safe_load(text)
        if isinstance(parsed, dict) and "proxies" in parsed:
            logger.debug("Detected Clash/Mihomo YAML format")
            return parse_clash_yaml(data)
    except yaml.YAMLError:
        pass

    # 2. Try Sing-box JSON
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and "outbounds" in parsed:
            logger.debug("Detected Sing-box JSON format")
            return parse_singbox_json(data)
    except json.JSONDecodeError:
        pass

    # 3. Try plain proxy URL list
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    proxy_lines = [ln for ln in lines if any(ln.startswith(s) for s in PROXY_SCHEMES)]
    if proxy_lines:
        logger.debug("Detected plain proxy URL list (%d urls)", len(proxy_lines))
        return parse_proxy_url_list(proxy_lines)

    # 4. Try Base64
    try:
        nodes = parse_base64_list(data)
        if nodes:
            logger.debug("Detected Base64-encoded proxy list (%d nodes)", len(nodes))
            return nodes
    except Exception as exc:
        logger.debug("Base64 parse attempt failed: %s", exc)

    raise DetectionError(
        ErrorCode.UNSUPPORTED_SUBSCRIPTION_FORMAT,
        "Cannot determine subscription format",
    )


class DetectionError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
