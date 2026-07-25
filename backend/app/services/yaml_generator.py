"""Platform-aware Clash/Mihomo YAML and Sing-Box JSON generator."""
import copy
import json
import logging

import yaml

from app.services.node_pipeline import classify_node_region
from app.services.mihomo_defaults import (
    MIHOMO_HEALTH_CHECK_URL,
    MIHOMO_SERVICE_GROUP_DEFAULTS,
)
from app.services.output_formats import (
    OUTPUT_FORMAT_CLASH,
    OUTPUT_FORMAT_CLASH_META,
    OUTPUT_FORMAT_SING_BOX,
    validate_output_format,
)
from app.services.template_service import get_template

logger = logging.getLogger(__name__)

REGION_GROUP_NAMES = {
    "香港节点",
    "日本节点",
    "美国节点",
    "新加坡节点",
    "台湾节点",
}

CLASH_SUPPORTED_TYPES = {"ss", "ssr", "vmess", "trojan"}
CLASH_META_SUPPORTED_TYPES = CLASH_SUPPORTED_TYPES | {
    "vless",
    "anytls",
    "hysteria",
    "hysteria2",
    "tuic",
    "mieru",
}
SING_BOX_SUPPORTED_TYPES = {
    "ss",
    "vmess",
    "vless",
    "trojan",
    "anytls",
    "hysteria",
    "hysteria2",
    "tuic",
}
TLS_BY_DEFAULT = {"trojan", "anytls", "hysteria", "hysteria2", "tuic"}


def compatible_nodes(nodes: list, output_format: str) -> list:
    """Return only nodes supported by the selected client platform."""
    output_format = validate_output_format(output_format)
    if output_format == OUTPUT_FORMAT_CLASH:
        supported_types = CLASH_SUPPORTED_TYPES
    elif output_format == OUTPUT_FORMAT_CLASH_META:
        supported_types = CLASH_META_SUPPORTED_TYPES
    else:
        supported_types = SING_BOX_SUPPORTED_TYPES
    compatible = [node for node in nodes if node.get("type") in supported_types]
    if output_format == OUTPUT_FORMAT_SING_BOX:
        compatible = [
            node
            for node in compatible
            if not (
                node.get("type") == "tuic"
                and (node.get("raw") or {}).get("token")
            )
        ]
    return compatible


def generate_config(nodes: list, rule_content: str = None, output_format: str = "clash_meta",
                    template_override: str = None) -> str:
    """Generate a complete config for the selected output platform."""
    output_format = validate_output_format(output_format)
    if output_format == OUTPUT_FORMAT_SING_BOX:
        return _generate_sing_box(nodes, rule_content, template_override)
    return _generate_clash_yaml(nodes, rule_content, output_format, template_override)


def _generate_clash_yaml(nodes: list, rule_content: str, output_format: str,
                         template_override: str = None) -> str:
    template_str = (
        template_override
        if template_override is not None
        else get_template(output_format)
    )
    try:
        config = yaml.safe_load(template_str) or {}
    except yaml.YAMLError:
        config = {}

    platform_nodes = compatible_nodes(nodes, output_format)

    proxy_list = []
    proxy_names = []
    for node in platform_nodes:
        raw = copy.deepcopy(node.get("raw", {}))
        raw["name"] = node["name"]
        proxy_list.append(raw)
        proxy_names.append(node["name"])
    config["proxies"] = proxy_list

    config["proxy-groups"] = _build_mihomo_groups(proxy_names)
    config["rules"] = _parse_clash_rules(rule_content)
    return yaml.dump(config, allow_unicode=True, sort_keys=False, default_flow_style=False)


def _build_mihomo_groups(proxy_names: list[str]) -> list[dict]:
    """Build all managed Mihomo groups and inject the current original nodes."""
    groups = []
    managed_exits = ["🚀 自选节点", "⚡ 自动选择", "🛟 故障转移"]

    if proxy_names:
        groups.extend([
            {
                "name": "🚀 自选节点",
                "type": "select",
                "proxies": proxy_names[:],
            },
            {
                "name": "⚡ 自动选择",
                "type": "url-test",
                "url": MIHOMO_HEALTH_CHECK_URL,
                "interval": 300,
                "tolerance": 50,
                "lazy": True,
                "proxies": proxy_names[:],
            },
            {
                "name": "🛟 故障转移",
                "type": "fallback",
                "url": MIHOMO_HEALTH_CHECK_URL,
                "interval": 300,
                "lazy": True,
                "proxies": proxy_names[:],
            },
        ])

    common_options = (
        managed_exits + proxy_names + ["DIRECT", "REJECT"]
        if proxy_names
        else ["DIRECT", "REJECT"]
    )
    for group_name, _default_policy in MIHOMO_SERVICE_GROUP_DEFAULTS:
        groups.append({
            "name": group_name,
            "type": "select",
            "proxies": common_options[:],
        })
    return groups


def _generate_sing_box(nodes: list, rule_content: str,
                       template_override: str = None) -> str:
    template_str = (
        template_override
        if template_override is not None
        else get_template(OUTPUT_FORMAT_SING_BOX)
    )
    try:
        config = json.loads(template_str)
    except (json.JSONDecodeError, TypeError):
        config = {}

    platform_nodes = compatible_nodes(nodes, OUTPUT_FORMAT_SING_BOX)
    node_outbounds = [_node_to_sing_box(node) for node in platform_nodes]
    node_names = [node["name"] for node in platform_nodes]

    outbounds = []
    if node_names:
        outbounds.extend([
            {
                "type": "selector",
                "tag": "节点选择",
                "outbounds": ["自动选择"] + node_names + ["direct"],
                "default": "自动选择",
            },
            {
                "type": "urltest",
                "tag": "自动选择",
                "outbounds": node_names,
                "url": "https://www.gstatic.com/generate_204",
                "interval": "5m",
            },
            {
                # Sing-Box has no fallback outbound. A URLTest provides the
                # closest automatic failover behavior for existing rule names.
                "type": "urltest",
                "tag": "故障转移",
                "outbounds": node_names,
                "url": "https://www.gstatic.com/generate_204",
                "interval": "5m",
            },
        ])
    else:
        outbounds.append({
            "type": "selector",
            "tag": "节点选择",
            "outbounds": ["direct"],
            "default": "direct",
        })

    for region_name in REGION_GROUP_NAMES:
        region_nodes = [
            node["name"]
            for node in platform_nodes
            if region_name in classify_node_region(node["name"])
        ]
        if region_nodes:
            outbounds.append({
                "type": "selector",
                "tag": region_name,
                "outbounds": region_nodes,
            })

    outbounds.extend(node_outbounds)
    outbounds.append({"type": "direct", "tag": "direct"})
    config["outbounds"] = outbounds

    route = config.setdefault("route", {})
    template_rules = route.get("rules")
    if not isinstance(template_rules, list):
        template_rules = []
    converted_rules, final_outbound, rule_sets = _convert_rules_to_sing_box(rule_content)
    route["rules"] = template_rules + converted_rules
    if final_outbound:
        route["final"] = final_outbound
    if rule_sets:
        existing_rule_sets = route.get("rule_set")
        if not isinstance(existing_rule_sets, list):
            existing_rule_sets = []
        existing_tags = {
            item.get("tag") for item in existing_rule_sets if isinstance(item, dict)
        }
        route["rule_set"] = existing_rule_sets + [
            item for item in rule_sets if item["tag"] not in existing_tags
        ]

    return json.dumps(config, ensure_ascii=False, indent=2) + "\n"


def _parse_clash_rules(rule_content: str | None) -> list:
    if not rule_content:
        return []
    try:
        parsed = yaml.safe_load(rule_content)
        if isinstance(parsed, dict) and isinstance(parsed.get("rules"), list):
            return parsed["rules"]
    except yaml.YAMLError:
        logger.warning("Failed to parse rule content; using empty rules")
    return []


def _node_to_sing_box(node: dict) -> dict:
    raw = node.get("raw", {})
    node_type = node.get("type")
    sing_box_raw = node.get("sing_box_raw")
    if isinstance(sing_box_raw, dict):
        outbound = copy.deepcopy(sing_box_raw)
        outbound["tag"] = node["name"]
        outbound["server"] = node.get("server", outbound.get("server", ""))
        outbound["server_port"] = int(
            node.get("port") or outbound.get("server_port") or 0
        )
        return outbound

    outbound_type = "shadowsocks" if node_type == "ss" else node_type
    outbound = {
        "type": outbound_type,
        "tag": node["name"],
        "server": node.get("server", ""),
        "server_port": int(node.get("port") or 0),
    }

    if node_type == "ss":
        outbound["method"] = node.get("cipher") or raw.get("cipher", "")
        outbound["password"] = node.get("password") or raw.get("password", "")
        if raw.get("plugin"):
            plugin, plugin_opts = _plugin_to_sing_box(
                raw["plugin"], raw.get("plugin-opts") or {}
            )
            outbound["plugin"] = plugin
            if plugin_opts:
                outbound["plugin_opts"] = plugin_opts
    elif node_type in {"vmess", "vless"}:
        outbound["uuid"] = node.get("uuid") or raw.get("uuid", "")
        if node_type == "vmess":
            outbound["security"] = raw.get("cipher", "auto")
            outbound["alter_id"] = int(raw.get("alterId", 0) or 0)
        flow = raw.get("flow")
        if node_type == "vless" and flow:
            outbound["flow"] = flow
        if raw.get("packet-encoding"):
            outbound["packet_encoding"] = raw["packet-encoding"]
        if node_type == "vmess":
            if "global-padding" in raw:
                outbound["global_padding"] = raw["global-padding"]
            if "authenticated-length" in raw:
                outbound["authenticated_length"] = raw["authenticated-length"]
    elif node_type in {"trojan", "anytls"}:
        outbound["password"] = node.get("password") or raw.get("password", "")
        if node_type == "anytls":
            _copy_to_sing_box(
                raw,
                outbound,
                {
                    "idle-session-check-interval": "idle_session_check_interval",
                    "idle-session-timeout": "idle_session_timeout",
                    "min-idle-session": "min_idle_session",
                },
            )
            for key in ("idle_session_check_interval", "idle_session_timeout"):
                if key in outbound:
                    outbound[key] = _seconds_duration(outbound[key])
    elif node_type == "hysteria":
        outbound["auth_str"] = raw.get("auth-str") or node.get("password", "")
        outbound["up_mbps"] = _mbps_value(raw.get("up"))
        outbound["down_mbps"] = _mbps_value(raw.get("down"))
        if raw.get("obfs"):
            outbound["obfs"] = raw["obfs"]
        _copy_to_sing_box(
            raw,
            outbound,
            {
                "recv-window-conn": "recv_window_conn",
                "recv-window": "recv_window",
                "disable_mtu_discovery": "disable_mtu_discovery",
            },
        )
    elif node_type == "hysteria2":
        outbound["password"] = node.get("password") or raw.get("password", "")
        if raw.get("ports"):
            outbound["server_ports"] = _server_ports(raw["ports"])
        if raw.get("hop-interval") not in (None, ""):
            outbound["hop_interval"] = _seconds_duration(raw["hop-interval"])
        outbound["up_mbps"] = _mbps_value(raw.get("up"))
        outbound["down_mbps"] = _mbps_value(raw.get("down"))
        if raw.get("obfs"):
            outbound["obfs"] = {
                "type": raw["obfs"],
                "password": raw.get("obfs-password", ""),
            }
            if raw.get("obfs-min-packet-size"):
                outbound["obfs"]["min_packet_size"] = raw["obfs-min-packet-size"]
            if raw.get("obfs-max-packet-size"):
                outbound["obfs"]["max_packet_size"] = raw["obfs-max-packet-size"]
        if raw.get("bbr-profile"):
            outbound["bbr_profile"] = raw["bbr-profile"]
    elif node_type == "tuic":
        if raw.get("uuid"):
            outbound["uuid"] = raw["uuid"]
            outbound["password"] = raw.get("password", "")
        if raw.get("token"):
            # Sing-Box supports TUIC v5 only. Do not reinterpret a v4 token as
            # a v5 UUID/password pair.
            raise ValueError("Sing-Box output does not support TUIC v4 token nodes")
        _copy_to_sing_box(
            raw,
            outbound,
            {
                "congestion-controller": "congestion_control",
                "udp-relay-mode": "udp_relay_mode",
                "reduce-rtt": "zero_rtt_handshake",
            },
        )
        if raw.get("heartbeat-interval") not in (None, ""):
            outbound["heartbeat"] = _milliseconds_duration(
                raw["heartbeat-interval"]
            )

    tls_enabled = bool(
        node.get("tls")
        or raw.get("tls")
        or raw.get("reality-opts")
        or node_type in TLS_BY_DEFAULT
    )
    if tls_enabled:
        tls = {"enabled": True}
        server_name = (
            node.get("sni")
            or raw.get("servername")
            or raw.get("sni")
        )
        if server_name:
            tls["server_name"] = server_name
        if raw.get("skip-cert-verify"):
            tls["insecure"] = True
        fingerprint = raw.get("client-fingerprint")
        if fingerprint:
            tls["utls"] = {"enabled": True, "fingerprint": fingerprint}
        reality = raw.get("reality-opts") or node.get("reality_opts") or {}
        if reality:
            tls["reality"] = {
                "enabled": True,
                "public_key": reality.get("public-key", ""),
                "short_id": reality.get("short-id", ""),
            }
        ech = raw.get("ech-opts") or {}
        if ech.get("enable"):
            config = ech.get("config") or []
            if isinstance(config, str):
                config = [config] if config else []
            tls["ech"] = {
                "enabled": True,
                "config": config,
            }
            if ech.get("query-server-name"):
                tls["ech"]["query_server_name"] = ech["query-server-name"]
        outbound["tls"] = tls

    network = node.get("network") or raw.get("network") or "tcp"
    if network == "ws":
        opts = node.get("ws_opts") or raw.get("ws-opts") or {}
        transport = {"type": "ws", "path": opts.get("path", "/")}
        if opts.get("headers"):
            transport["headers"] = opts["headers"]
        outbound["transport"] = transport
    elif network == "grpc":
        opts = node.get("grpc_opts") or raw.get("grpc-opts") or {}
        outbound["transport"] = {
            "type": "grpc",
            "service_name": opts.get("grpc-service-name", ""),
        }
    elif network in {"http", "h2"}:
        opts = raw.get("h2-opts") or {}
        transport = {"type": "http"}
        if opts.get("path"):
            transport["path"] = opts["path"]
        if opts.get("host"):
            transport["host"] = opts["host"]
        outbound["transport"] = transport

    return outbound


def _copy_to_sing_box(source: dict, target: dict, mapping: dict[str, str]) -> None:
    for source_key, target_key in mapping.items():
        if source_key in source and source[source_key] not in (None, ""):
            target[target_key] = copy.deepcopy(source[source_key])


def _plugin_to_sing_box(plugin: str, options: dict) -> tuple[str, str]:
    if plugin == "obfs":
        parts = []
        if options.get("mode"):
            parts.append(f"obfs={options['mode']}")
        if options.get("host"):
            parts.append(f"obfs-host={options['host']}")
        return "obfs-local", ";".join(parts)

    parts = []
    for key, value in options.items():
        if key == "mode" and plugin == "v2ray-plugin":
            continue
        if value is True:
            parts.append(str(key))
        elif value not in (False, None, ""):
            parts.append(f"{key}={value}")
    return plugin, ";".join(parts)


def _mbps_value(value):
    if value in (None, ""):
        return 0
    if isinstance(value, (int, float)):
        return value
    text = str(value).strip()
    try:
        return float(text.split()[0])
    except (TypeError, ValueError):
        return 0


def _server_ports(value) -> list:
    if isinstance(value, list):
        return copy.deepcopy(value)
    result = []
    for item in str(value).split(","):
        item = item.strip()
        if not item:
            continue
        if "-" in item:
            start, end = item.split("-", 1)
            result.append(f"{int(start)}:{int(end)}")
        else:
            result.append(int(item))
    return result


def _seconds_duration(value) -> str:
    text = str(value).strip()
    return text if text.endswith(("ms", "s", "m", "h")) else f"{text}s"


def _milliseconds_duration(value) -> str:
    text = str(value).strip()
    return text if text.endswith(("ms", "s", "m", "h")) else f"{text}ms"


def _policy_to_sing_box(policy: str) -> tuple[str | None, bool]:
    normalized = policy.strip()
    upper = normalized.upper()
    if upper == "DIRECT":
        return "direct", False
    if upper in {"REJECT", "REJECT-DROP"}:
        return None, True
    return normalized, False


def _route_action(policy: str) -> dict:
    outbound, reject = _policy_to_sing_box(policy)
    if reject:
        return {"action": "reject"}
    return {"action": "route", "outbound": outbound}


def _convert_rules_to_sing_box(rule_content: str | None):
    converted = []
    final_outbound = None
    rule_sets = []
    rule_set_tags = set()

    for raw_rule in _parse_clash_rules(rule_content):
        if not isinstance(raw_rule, str):
            continue
        parts = [part.strip() for part in raw_rule.split(",")]
        rule_type = parts[0].upper()
        if rule_type == "MATCH" and len(parts) >= 2:
            outbound, reject = _policy_to_sing_box(parts[1])
            if reject:
                converted.append({"action": "reject"})
            else:
                final_outbound = outbound
            continue
        if len(parts) < 3:
            continue

        value, policy = parts[1], parts[2]
        field_map = {
            "DOMAIN": "domain",
            "DOMAIN-SUFFIX": "domain_suffix",
            "DOMAIN-KEYWORD": "domain_keyword",
            "IP-CIDR": "ip_cidr",
            "IP-CIDR6": "ip_cidr",
            "SRC-IP-CIDR": "source_ip_cidr",
            "PROCESS-NAME": "process_name",
            "DST-PORT": "port",
            "SRC-PORT": "source_port",
            "NETWORK": "network",
        }
        field = field_map.get(rule_type)
        if field:
            if field in {"port", "source_port"}:
                try:
                    match_value = int(value)
                except ValueError:
                    continue
            else:
                match_value = value.lower() if field == "network" else value
            converted.append({field: match_value, **_route_action(policy)})
            continue

        if rule_type in {"GEOIP", "GEOSITE"}:
            prefix = "geoip" if rule_type == "GEOIP" else "geosite"
            tag = f"{prefix}-{value.lower()}"
            converted.append({"rule_set": tag, **_route_action(policy)})
            if tag not in rule_set_tags:
                rule_set_tags.add(tag)
                repository = "sing-geoip" if prefix == "geoip" else "sing-geosite"
                rule_sets.append({
                    "type": "remote",
                    "tag": tag,
                    "format": "binary",
                    "url": (
                        f"https://raw.githubusercontent.com/SagerNet/{repository}/"
                        f"rule-set/{tag}.srs"
                    ),
                })
            continue

        logger.warning("Skipping unsupported Sing-Box rule type: %s", rule_type)

    return converted, final_outbound, rule_sets
