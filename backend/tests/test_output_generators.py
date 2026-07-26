"""Tests for platform-aware output config generation."""
import json

import pytest
import yaml
from pydantic import ValidationError

from app.schemas.conversion import CreateConversionSchema
from app.services.template_service import TemplateValidationError, validate_template
from app.services.yaml_generator import compatible_nodes, generate_config
from app.services.seed_loader import (
    load_default_rule_seed,
    load_template_seeds,
)
from app.services.rule_service import RuleValidationError, validate_rule_content
from app.parsers.protocols.vless import parse_vless
from app.parsers.singbox_json import parse_singbox_json

DEFAULT_SYSTEM_RULE_CONTENT = load_default_rule_seed()
_TEMPLATE_SEEDS = load_template_seeds()
DEFAULT_CLASH_TEMPLATE = _TEMPLATE_SEEDS["clash"]
DEFAULT_CLASH_META_TEMPLATE = _TEMPLATE_SEEDS["clash_meta"]
DEFAULT_SING_BOX_TEMPLATE = _TEMPLATE_SEEDS["sing_box"]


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
proxy-groups:
  - name: 节点选择
    type: select
    proxies: [自动选择, 故障转移, DIRECT]
  - name: 自动选择
    type: url-test
    url: https://www.gstatic.com/generate_204
    interval: 300
    include-all-proxies: true
  - name: 故障转移
    type: fallback
    url: https://www.gstatic.com/generate_204
    interval: 300
    include-all-proxies: true
  - name: 香港节点
    type: select
    include-all-proxies: true
    filter: 香港|HK
rule-providers:
  geoip-cn:
    sing-box:
      type: remote
      format: binary
      url: https://raw.githubusercontent.com/SagerNet/sing-geoip/rule-set/geoip-cn.srs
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
    assert "香港节点" not in outbounds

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


@pytest.mark.parametrize(
    ("output_format", "template"),
    [
        ("clash_meta", "invalid: ["),
        ("sing_box", "{invalid"),
    ],
)
def test_generator_rejects_invalid_templates_without_empty_fallback(
    output_format,
    template,
):
    with pytest.raises(ValueError, match="Invalid output template"):
        generate_config(
            [],
            "rules:\n  - MATCH,DIRECT\n",
            output_format,
            template_override=template,
        )


def test_generator_rejects_invalid_rule_without_empty_fallback():
    with pytest.raises(ValueError, match="Invalid rule YAML"):
        generate_config(
            [],
            "rules: [",
            "clash_meta",
            template_override=DEFAULT_CLASH_META_TEMPLATE,
        )


def test_create_conversion_requires_supported_output_format():
    base = {"name": "test", "sourceIds": ["src_1"]}

    with pytest.raises(ValidationError):
        CreateConversionSchema(**base)
    with pytest.raises(ValidationError):
        CreateConversionSchema(**base, outputFormat="unknown")

    payload = CreateConversionSchema(**base, outputFormat="sing-box")
    assert payload.outputFormat == "sing_box"


def test_default_mihomo_template_contains_only_base_runtime_settings():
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

    assert "proxy-groups" not in template
    assert "rule-providers" not in template
    assert "rules" not in template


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

    default_document = yaml.safe_load(DEFAULT_SYSTEM_RULE_CONTENT)
    referenced_policies = {
        (
            rule.split(",")[1]
            if rule.startswith("MATCH,")
            else rule.split(",")[2]
        )
        for rule in default_document["rules"]
    }
    expected_group_names = {
        group["name"]
        for group in default_document["proxy-groups"]
        if group["name"] in referenced_policies
    }
    expected_group_names.update({
        "🚀 自选节点",
        "⚡ 自动选择",
        "🛟 故障转移",
    })
    assert set(groups) == expected_group_names
    expected_options = [
        "🚀 自选节点",
        "⚡ 自动选择",
        "🛟 故障转移",
        *node_names,
        "DIRECT",
        "REJECT",
    ]
    for group_name in expected_group_names:
        if group_name not in {
            "🚀 自选节点",
            "⚡ 自动选择",
            "🛟 故障转移",
        }:
            assert groups[group_name]["proxies"] == expected_options
    assert config["rules"][-1] == "MATCH,🐟 漏网之鱼"


def test_unreferenced_groups_and_rule_providers_are_removed_from_final_config():
    document = yaml.safe_load(DEFAULT_SYSTEM_RULE_CONTENT)
    document["rules"] = [
        rule
        for rule in document["rules"]
        if "跟踪统计" not in rule and "tracker-domain" not in rule
    ]
    content = yaml.safe_dump(document, allow_unicode=True, sort_keys=False)

    config = yaml.safe_load(generate_config(
        [_node("香港 SS", "ss", cipher="aes-256-gcm", password="secret")],
        content,
        "clash_meta",
        template_override=DEFAULT_CLASH_META_TEMPLATE,
    ))

    assert "tracker-domain" not in config.get("rule-providers", {})
    assert all(
        group["name"] != "🕵️ 跟踪统计"
        for group in config["proxy-groups"]
    )
    assert all("跟踪统计" not in rule for rule in config["rules"])


def test_referenced_filtered_group_is_populated_from_current_nodes():
    document = yaml.safe_load(RULES)
    document["proxy-groups"][0]["proxies"].insert(0, "香港节点")
    content = yaml.safe_dump(document, allow_unicode=True, sort_keys=False)

    config = json.loads(generate_config(
        [
            _node("香港 SS", "ss", cipher="aes-256-gcm", password="secret"),
            _node("美国 SS", "ss", cipher="aes-256-gcm", password="secret"),
        ],
        content,
        "sing_box",
        template_override=DEFAULT_SING_BOX_TEMPLATE,
    ))
    outbounds = {item["tag"]: item for item in config["outbounds"]}

    assert outbounds["香港节点"]["outbounds"] == ["香港 SS"]


def test_referenced_filtered_group_rejects_empty_actual_output_but_allows_preview():
    document = yaml.safe_load(RULES)
    document["proxy-groups"][0]["proxies"].insert(0, "香港节点")
    content = yaml.safe_dump(document, allow_unicode=True, sort_keys=False)

    preview = json.loads(generate_config(
        [],
        content,
        "sing_box",
        template_override=DEFAULT_SING_BOX_TEMPLATE,
    ))
    preview_outbounds = {
        item["tag"]: item
        for item in preview["outbounds"]
    }
    assert preview_outbounds["香港节点"]["outbounds"] == ["direct"]

    with pytest.raises(ValueError, match="has no matching proxy nodes"):
        generate_config(
            [_node("美国 SS", "ss", cipher="aes-256-gcm", password="secret")],
            content,
            "clash_meta",
            template_override=DEFAULT_CLASH_META_TEMPLATE,
        )


def test_rule_validation_rejects_undefined_groups_and_providers():
    with pytest.raises(RuleValidationError, match="undefined proxy group"):
        validate_rule_content("rules:\n  - MATCH,不存在\n")

    with pytest.raises(RuleValidationError, match="undefined rule provider"):
        validate_rule_content(
            "rules:\n"
            "  - RULE-SET,missing,DIRECT\n"
            "  - MATCH,DIRECT\n"
        )
