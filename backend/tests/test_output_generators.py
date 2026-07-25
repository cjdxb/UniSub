"""Tests for platform-aware output config generation."""
import json

import pytest
import yaml
from pydantic import ValidationError

from app.schemas.conversion import CreateConversionSchema
from app.services.template_service import TemplateValidationError, validate_template
from app.services.yaml_generator import compatible_nodes, generate_config
from app.services.setup_service import (
    DEFAULT_CLASH_TEMPLATE,
    DEFAULT_CLASH_META_TEMPLATE,
    DEFAULT_SING_BOX_TEMPLATE,
    DEFAULT_SYSTEM_RULE_CONTENT,
)
from app.services.mihomo_defaults import MIHOMO_SERVICE_GROUP_DEFAULTS
from app.services.rule_service import validate_rule_content
from app.parsers.protocols.vless import parse_vless
from app.parsers.singbox_json import parse_singbox_json


def _node(name: str, node_type: str, **raw_fields):
    raw = {
        "name": name,
        "type": node_type,
        "server": "proxy.example.com",
        "port": 443,
        **raw_fields,
    }
    return {
        "name": name,
        "type": node_type,
        "server": "proxy.example.com",
        "port": 443,
        "cipher": raw.get("cipher"),
        "password": raw.get("password"),
        "uuid": raw.get("uuid"),
        "tls": raw.get("tls", False),
        "sni": raw.get("servername", ""),
        "network": raw.get("network", "tcp"),
        "ws_opts": raw.get("ws-opts", {}),
        "grpc_opts": raw.get("grpc-opts", {}),
        "reality_opts": raw.get("reality-opts", {}),
        "raw": raw,
    }


RULES = """\
rules:
  - DOMAIN-SUFFIX,example.com,节点选择
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
"""


def test_clash_filters_vless_but_meta_keeps_it():
    nodes = [
        _node("SS", "ss", cipher="aes-256-gcm", password="secret"),
        _node("VLESS", "vless", uuid="test-uuid", tls=True),
    ]

    clash_nodes = compatible_nodes(nodes, "clash")
    meta_nodes = compatible_nodes(nodes, "clash_meta")

    assert [node["name"] for node in clash_nodes] == ["SS"]
    assert [node["name"] for node in meta_nodes] == ["SS", "VLESS"]

    clash = yaml.safe_load(generate_config(
        nodes, RULES, "clash", template_override=DEFAULT_CLASH_TEMPLATE,
    ))
    meta = yaml.safe_load(generate_config(
        nodes, RULES, "clash_meta", template_override=DEFAULT_CLASH_META_TEMPLATE,
    ))
    assert [proxy["name"] for proxy in clash["proxies"]] == ["SS"]
    assert [proxy["name"] for proxy in meta["proxies"]] == ["SS", "VLESS"]
    assert all(group["name"] not in {"DIRECT", "REJECT"} for group in meta["proxy-groups"])


def test_sing_box_generates_json_outbounds_groups_and_rules():
    nodes = [
        _node("香港 SS", "ss", cipher="aes-256-gcm", password="secret"),
        _node(
            "VLESS Reality",
            "vless",
            uuid="test-uuid",
            tls=True,
            servername="www.example.com",
            **{
                "client-fingerprint": "chrome",
                "reality-opts": {"public-key": "public", "short-id": "abcd"},
            },
        ),
    ]

    config = json.loads(generate_config(
        nodes, RULES, "sing_box", template_override=DEFAULT_SING_BOX_TEMPLATE,
    ))
    outbounds = {outbound["tag"]: outbound for outbound in config["outbounds"]}

    assert outbounds["香港 SS"]["type"] == "shadowsocks"
    assert outbounds["VLESS Reality"]["type"] == "vless"
    assert outbounds["VLESS Reality"]["tls"]["reality"]["public_key"] == "public"
    assert outbounds["节点选择"]["type"] == "selector"
    assert outbounds["自动选择"]["type"] == "urltest"
    assert outbounds["香港节点"]["outbounds"] == ["香港 SS"]

    route = config["route"]
    assert route["final"] == "节点选择"
    assert any(
        rule.get("domain_suffix") == "example.com"
        and rule.get("outbound") == "节点选择"
        for rule in route["rules"]
    )
    assert any(rule.get("rule_set") == "geoip-cn" for rule in route["rules"])
    assert any(item.get("tag") == "geoip-cn" for item in route["rule_set"])


def test_reality_flow_survives_uri_to_both_supported_outputs():
    node = parse_vless(
        "vless://550e8400-e29b-41d4-a716-446655440000@example.com:443"
        "?encryption=none&security=reality&flow=xtls-rprx-vision"
        "&sni=www.example.com&fp=chrome&pbk=public-key&sid=abcd#Reality"
    )

    clash_meta = yaml.safe_load(generate_config(
        [node], RULES, "clash_meta", template_override=DEFAULT_CLASH_META_TEMPLATE,
    ))
    assert clash_meta["proxies"][0]["flow"] == "xtls-rprx-vision"

    sing_box = json.loads(generate_config(
        [node], RULES, "sing_box", template_override=DEFAULT_SING_BOX_TEMPLATE,
    ))
    outbound = next(item for item in sing_box["outbounds"] if item.get("tag") == "Reality")
    assert outbound["flow"] == "xtls-rprx-vision"
    assert outbound["tls"]["reality"]["public_key"] == "public-key"


def test_new_protocol_compatibility_and_sing_box_generation():
    nodes = [
        _node(
            "AnyTLS",
            "anytls",
            password="any-secret",
            sni="any.example.com",
            **{"idle-session-timeout": 30},
        ),
        _node(
            "HY1",
            "hysteria",
            **{"auth-str": "hy1-secret", "up": "30 Mbps", "down": "100 Mbps"},
        ),
        _node(
            "HY2",
            "hysteria2",
            password="hy2-secret",
            sni="hy.example.com",
            ports="443,8443-8450",
            obfs="salamander",
            **{"obfs-password": "obfs-secret"},
        ),
        _node(
            "TUIC",
            "tuic",
            uuid="test-uuid",
            password="tuic-secret",
            sni="tuic.example.com",
            **{"congestion-controller": "bbr", "udp-relay-mode": "native"},
        ),
        _node("TUIC v4", "tuic", token="legacy-token"),
        _node(
            "Mieru",
            "mieru",
            username="user",
            password="mieru-secret",
            transport="TCP",
        ),
    ]

    meta_names = [
        node["name"] for node in compatible_nodes(nodes, "clash_meta")
    ]
    sing_names = [
        node["name"] for node in compatible_nodes(nodes, "sing_box")
    ]
    assert meta_names == ["AnyTLS", "HY1", "HY2", "TUIC", "TUIC v4", "Mieru"]
    assert sing_names == ["AnyTLS", "HY1", "HY2", "TUIC"]

    config = json.loads(generate_config(
        nodes, RULES, "sing_box", template_override=DEFAULT_SING_BOX_TEMPLATE,
    ))
    outbounds = {item.get("tag"): item for item in config["outbounds"]}
    assert outbounds["AnyTLS"]["type"] == "anytls"
    assert outbounds["AnyTLS"]["tls"]["enabled"] is True
    assert outbounds["HY1"]["auth_str"] == "hy1-secret"
    assert outbounds["HY2"]["server_ports"] == [443, "8443:8450"]
    assert outbounds["HY2"]["obfs"]["password"] == "obfs-secret"
    assert outbounds["TUIC"]["congestion_control"] == "bbr"


def test_sing_box_input_round_trip_preserves_unknown_outbound_fields():
    source = {
        "outbounds": [{
            "type": "anytls",
            "tag": "Original",
            "server": "example.com",
            "server_port": 443,
            "password": "secret",
            "tls": {"enabled": True, "server_name": "www.example.com"},
            "future_field": {"must": "survive"},
        }],
    }
    node = parse_singbox_json(json.dumps(source).encode())[0]
    node["name"] = "Renamed"
    output = json.loads(generate_config(
        [node], RULES, "sing_box", template_override=DEFAULT_SING_BOX_TEMPLATE,
    ))
    outbound = next(item for item in output["outbounds"] if item.get("tag") == "Renamed")
    assert outbound["future_field"] == {"must": "survive"}


def test_sing_box_template_requires_json_while_clash_accepts_yaml():
    assert validate_template('{"route": {}}', "sing_box") == {"route": {}}
    assert validate_template("mixed-port: 7890\n", "clash") == {"mixed-port": 7890}

    with pytest.raises(TemplateValidationError):
        validate_template("mixed-port: 7890\n", "sing_box")


def test_create_conversion_requires_supported_output_format():
    base = {"name": "test", "sourceIds": ["src_1"]}

    with pytest.raises(ValidationError):
        CreateConversionSchema(**base)
    with pytest.raises(ValidationError):
        CreateConversionSchema(**base, outputFormat="unknown")

    payload = CreateConversionSchema(**base, outputFormat="sing-box")
    assert payload.outputFormat == "sing_box"


def test_default_mihomo_template_has_required_dns_and_rule_providers():
    template = yaml.safe_load(DEFAULT_CLASH_META_TEMPLATE)

    assert template["ipv6"] is False
    assert template["dns"]["enable"] is True
    assert template["dns"]["ipv6"] is False
    assert template["dns"]["enhanced-mode"] == "fake-ip"
    assert "+.nutsim.com" in template["dns"]["fake-ip-filter"]
    assert template["dns"]["nameserver-policy"]["nutsim.com"] == [
        "10.6.106.53",
        "180.184.1.1",
    ]
    assert template["dns"]["nameserver-policy"]["+.nutsim.com"] == [
        "10.6.106.53",
        "180.184.1.1",
    ]

    providers = template["rule-providers"]
    assert set(providers) == {
        "ads-domain",
        "tracker-domain",
        "cloudflare-ip",
        "telegram-ip",
    }
    assert providers["ads-domain"]["behavior"] == "domain"
    assert providers["cloudflare-ip"]["behavior"] == "ipcidr"
    assert all(provider["format"] == "mrs" for provider in providers.values())


def test_default_system_rules_cover_required_order_and_catch_all():
    rules = validate_rule_content(DEFAULT_SYSTEM_RULE_CONTENT)

    assert rules[-1] == "MATCH,🐟 漏网之鱼"
    assert "RULE-SET,ads-domain,🛑 广告服务" in rules
    assert "RULE-SET,tracker-domain,🕵️ 跟踪统计" in rules
    assert "RULE-SET,cloudflare-ip,☁️ Cloudflare,no-resolve" in rules
    assert "RULE-SET,telegram-ip,✈️ Telegram,no-resolve" in rules
    assert "GEOSITE,CN,🇨🇳 中国大陆网络" in rules
    assert "GEOIP,CN,🇨🇳 中国大陆网络,no-resolve" in rules

    # Specific service rules must precede their broader parent services.
    assert rules.index("DOMAIN,gemini.google.com,🤖 人工智能") < rules.index(
        "DOMAIN-SUFFIX,google.com,🔍 谷歌服务"
    )
    assert rules.index("DOMAIN,youtube.googleapis.com,▶️ YouTube") < rules.index(
        "DOMAIN-SUFFIX,googleapis.com,🔍 谷歌服务"
    )
    assert rules.index("DOMAIN-SUFFIX,steamcontent.com,⬇️ 下载与更新") < rules.index(
        "DOMAIN-SUFFIX,steampowered.com,🎮 游戏平台"
    )
    assert rules.index(
        "DOMAIN-SUFFIX,cloudflareinsights.com,🕵️ 跟踪统计"
    ) < rules.index("DOMAIN-SUFFIX,cloudflare.com,☁️ Cloudflare")


def test_mihomo_generation_builds_emoji_groups_with_all_node_options():
    nodes = [
        _node("香港 SS", "ss", cipher="aes-256-gcm", password="secret"),
        _node("美国 VLESS", "vless", uuid="test-uuid", tls=True),
    ]
    config = yaml.safe_load(generate_config(
        nodes,
        DEFAULT_SYSTEM_RULE_CONTENT,
        "clash_meta",
        template_override=DEFAULT_CLASH_META_TEMPLATE,
    ))
    groups = {group["name"]: group for group in config["proxy-groups"]}
    node_names = ["香港 SS", "美国 VLESS"]

    assert groups["🚀 自选节点"]["proxies"] == node_names
    assert groups["⚡ 自动选择"]["proxies"] == node_names
    assert groups["⚡ 自动选择"]["url"].startswith("https://")
    assert groups["🛟 故障转移"]["proxies"] == node_names

    expected_group_names = {
        name for name, _ in MIHOMO_SERVICE_GROUP_DEFAULTS
    }
    assert expected_group_names.issubset(groups)
    expected_options = [
        "🚀 自选节点",
        "⚡ 自动选择",
        "🛟 故障转移",
        *node_names,
        "DIRECT",
        "REJECT",
    ]
    for group_name in expected_group_names:
        assert groups[group_name]["proxies"] == expected_options
    assert config["rules"][-1] == "MATCH,🐟 漏网之鱼"
