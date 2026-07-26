"""Platform-aware Clash/Mihomo YAML and Sing-Box JSON generator."""
import copy
import json
import re

import yaml

from app.services.output_formats import (
    OUTPUT_FORMAT_CLASH,
    OUTPUT_FORMAT_CLASH_META,
    OUTPUT_FORMAT_SING_BOX,
    validate_output_format,
)
from app.services.template_service import get_template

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


def generate_config(nodes: list, rule_content: str, output_format: str = "clash_meta",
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
        config = yaml.safe_load(template_str)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid output template YAML: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("Output template must be a YAML mapping")

    platform_nodes = compatible_nodes(nodes, output_format)

    proxy_list = []
    for node in platform_nodes:
        raw = copy.deepcopy(node.get("raw", {}))
        raw["name"] = node["name"]
        proxy_list.append(raw)
    config["proxies"] = proxy_list

    rule_document = _parse_rule_document(rule_content)
    config["proxy-groups"] = _build_proxy_groups(
        rule_document,
        platform_nodes,
    )
    rule_providers = _build_clash_rule_providers(rule_document)
    if rule_providers:
        config["rule-providers"] = rule_providers
    else:
        config.pop("rule-providers", None)
    config["rules"] = rule_document.get("rules", [])
    return yaml.dump(config, allow_unicode=True, sort_keys=False, default_flow_style=False)


BUILTIN_POLICIES = {
    "DIRECT",
    "REJECT",
    "REJECT-DROP",
}


def _parse_rule_document(rule_content: str) -> dict:
    if not rule_content:
        raise ValueError("Rule content is required")
    try:
        parsed = yaml.safe_load(rule_content)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid rule YAML: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("Rule content must be a YAML mapping")
    return parsed


def _rule_policy(raw_rule: str) -> str | None:
    if not isinstance(raw_rule, str):
        return None
    parts = [part.strip() for part in raw_rule.split(",")]
    if not parts:
        return None
    if parts[0].upper() == "MATCH":
        return parts[1] if len(parts) >= 2 else None
    return parts[2] if len(parts) >= 3 else None


def _referenced_group_definitions(rule_document: dict) -> list[dict]:
    definitions = rule_document.get("proxy-groups")
    if not isinstance(definitions, list):
        return []

    ordered = [item for item in definitions if isinstance(item, dict)]
    by_name = {
        item.get("name"): item
        for item in ordered
        if isinstance(item.get("name"), str)
    }
    needed = {
        policy
        for policy in (
            _rule_policy(rule)
            for rule in rule_document.get("rules", [])
        )
        if policy in by_name
    }

    pending = list(needed)
    while pending:
        name = pending.pop()
        definition = by_name[name]
        for target in definition.get("proxies", []):
            if target in by_name and target not in needed:
                needed.add(target)
                pending.append(target)

    return [item for item in ordered if item.get("name") in needed]


def _matches_node_filter(node: dict, definition: dict) -> bool:
    name = node.get("name", "")
    include_filter = definition.get("filter")
    exclude_filter = definition.get("exclude-filter")
    exclude_type = definition.get("exclude-type")
    try:
        if include_filter and re.search(str(include_filter), name) is None:
            return False
        if exclude_filter and re.search(str(exclude_filter), name):
            return False
        if exclude_type and re.search(
            str(exclude_type),
            str(node.get("type", "")),
            flags=re.IGNORECASE,
        ):
            return False
    except re.error as exc:
        raise ValueError(
            f"Invalid proxy group filter for '{definition.get('name')}': {exc}"
        ) from exc
    return True


def _expand_proxy_group(definition: dict, nodes: list[dict]) -> dict:
    group = copy.deepcopy(definition)
    include_nodes = bool(
        group.pop("include-all", False)
        or group.pop("include-all-proxies", False)
    )
    group.pop("include-all-providers", None)
    group.pop("filter", None)
    group.pop("exclude-filter", None)
    group.pop("exclude-type", None)

    proxies = list(group.get("proxies") or [])
    if include_nodes:
        matched_names = [
            node["name"]
            for node in nodes
            if _matches_node_filter(node, definition)
        ]
        insertion_index = next(
            (
                index
                for index, target in enumerate(proxies)
                if str(target).upper() in BUILTIN_POLICIES
            ),
            len(proxies),
        )
        proxies[insertion_index:insertion_index] = matched_names

    group["proxies"] = list(dict.fromkeys(proxies))
    return group


def _build_proxy_groups(rule_document: dict, nodes: list[dict]) -> list[dict]:
    groups = [
        _expand_proxy_group(definition, nodes)
        for definition in _referenced_group_definitions(rule_document)
    ]
    if not nodes:
        for group in groups:
            if not group.get("proxies"):
                group["proxies"] = ["DIRECT"]
        return groups

    available_targets = {
        *(group["name"] for group in groups),
        *(node["name"] for node in nodes),
        *BUILTIN_POLICIES,
    }
    for group in groups:
        targets = group.get("proxies", [])
        if not targets:
            raise ValueError(
                f"Proxy group '{group['name']}' has no matching proxy nodes"
            )
        unknown_targets = [
            target for target in targets
            if target not in available_targets
        ]
        if unknown_targets:
            raise ValueError(
                f"Proxy group '{group['name']}' references unavailable proxy "
                f"'{unknown_targets[0]}'"
            )
    return groups


def _referenced_rule_provider_names(rule_document: dict) -> set[str]:
    names = set()
    for raw_rule in rule_document.get("rules", []):
        if not isinstance(raw_rule, str):
            raise ValueError("Rule entries must be strings")
        parts = [part.strip() for part in raw_rule.split(",")]
        if len(parts) >= 2 and parts[0].upper() == "RULE-SET":
            names.add(parts[1])
    return names


def _build_clash_rule_providers(rule_document: dict) -> dict:
    definitions = rule_document.get("rule-providers")
    if not isinstance(definitions, dict):
        return {}

    referenced_names = _referenced_rule_provider_names(rule_document)
    providers = {}
    for name, definition in definitions.items():
        if name not in referenced_names:
            continue
        if not isinstance(definition, dict):
            continue
        clash_definition = definition.get("clash", definition)
        if not isinstance(clash_definition, dict):
            continue
        clash_definition = copy.deepcopy(clash_definition)
        clash_definition.pop("sing-box", None)
        providers[name] = clash_definition
    return providers


def _generate_sing_box(nodes: list, rule_content: str,
                       template_override: str = None) -> str:
    template_str = (
        template_override
        if template_override is not None
        else get_template(OUTPUT_FORMAT_SING_BOX)
    )
    try:
        config = json.loads(template_str)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError(f"Invalid output template JSON: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("Output template must be a JSON object")

    platform_nodes = compatible_nodes(nodes, OUTPUT_FORMAT_SING_BOX)
    node_outbounds = [_node_to_sing_box(node) for node in platform_nodes]
    rule_document = _parse_rule_document(rule_content)
    groups = _build_proxy_groups(rule_document, platform_nodes)
    group_outbounds = [
        _proxy_group_to_sing_box(group)
        for group in groups
    ]
    referenced_targets = {
        target
        for group in groups
        for target in group.get("proxies", [])
    }
    referenced_targets.update(
        filter(
            None,
            (
                _rule_policy(rule)
                for rule in rule_document.get("rules", [])
            ),
        )
    )

    outbounds = group_outbounds
    outbounds.extend(node_outbounds)
    if any(str(target).upper() == "DIRECT" for target in referenced_targets):
        outbounds.append({"type": "direct", "tag": "direct"})
    if any(
        str(target).upper() in {"REJECT", "REJECT-DROP"}
        for target in referenced_targets
    ):
        outbounds.append({"type": "block", "tag": "reject"})
    config["outbounds"] = outbounds

    route = config.setdefault("route", {})
    template_rules = route.get("rules")
    if not isinstance(template_rules, list):
        template_rules = []
    converted_rules, final_outbound, rule_sets = _convert_rules_to_sing_box(
        rule_document
    )
    route["rules"] = template_rules + converted_rules
    if final_outbound:
        route["final"] = final_outbound
    else:
        route.pop("final", None)
    if rule_sets:
        route["rule_set"] = rule_sets
    else:
        route.pop("rule_set", None)

    return json.dumps(config, ensure_ascii=False, indent=2) + "\n"


def _proxy_group_to_sing_box(group: dict) -> dict:
    group_type = str(group.get("type", "select")).lower()
    outbound_type = "selector" if group_type == "select" else "urltest"
    targets = [
        _policy_to_sing_box_target(str(target))
        for target in group.get("proxies", [])
    ]
    targets = list(dict.fromkeys(filter(None, targets)))
    if not targets:
        raise ValueError(f"Proxy group '{group.get('name')}' has no available outbounds")

    outbound = {
        "type": outbound_type,
        "tag": group["name"],
        "outbounds": targets,
    }
    if outbound_type == "selector":
        outbound["default"] = targets[0]
    else:
        if group.get("url"):
            outbound["url"] = group["url"]
        if group.get("interval") not in (None, ""):
            outbound["interval"] = _seconds_duration(group["interval"])
        if group.get("tolerance") not in (None, ""):
            outbound["tolerance"] = group["tolerance"]
    return outbound


def _policy_to_sing_box_target(policy: str) -> str:
    upper = policy.strip().upper()
    if upper == "DIRECT":
        return "direct"
    if upper in {"REJECT", "REJECT-DROP"}:
        return "reject"
    return policy.strip()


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


def _sing_box_rule_set(
    name: str,
    provider_definitions: dict,
) -> dict:
    definition = provider_definitions.get(name)
    if not isinstance(definition, dict):
        raise ValueError(f"Missing rule provider '{name}' for Sing-Box output")
    sing_box_definition = definition.get("sing-box")
    if not isinstance(sing_box_definition, dict):
        raise ValueError(
            f"Rule provider '{name}' has no 'sing-box' definition"
        )
    rule_set = copy.deepcopy(sing_box_definition)
    rule_set["tag"] = name
    return rule_set


def _convert_rules_to_sing_box(rule_document: dict):
    converted = []
    final_outbound = None
    rule_sets = []
    rule_set_tags = set()
    provider_definitions = rule_document.get("rule-providers")
    if not isinstance(provider_definitions, dict):
        provider_definitions = {}

    for raw_rule in rule_document.get("rules", []):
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
            raise ValueError(f"Invalid Sing-Box source rule: '{raw_rule}'")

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
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid port in Sing-Box source rule: '{raw_rule}'"
                    ) from exc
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
                rule_sets.append(
                    _sing_box_rule_set(tag, provider_definitions)
                )
            continue

        if rule_type == "RULE-SET":
            tag = value
            converted.append({"rule_set": tag, **_route_action(policy)})
            if tag not in rule_set_tags:
                rule_set_tags.add(tag)
                rule_sets.append(
                    _sing_box_rule_set(tag, provider_definitions)
                )
            continue

        raise ValueError(
            f"Unsupported Sing-Box source rule type: '{rule_type}'"
        )

    return converted, final_outbound, rule_sets
