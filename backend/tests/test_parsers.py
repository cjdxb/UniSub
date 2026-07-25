"""Tests for subscription parsers."""
import base64
import json
import pytest

from app.parsers.base64_list import parse_base64_list
from app.parsers.protocols.ss import parse_ss
from app.parsers.protocols.vmess import parse_vmess
from app.parsers.protocols.vless import parse_vless
from app.parsers.protocols.trojan import parse_trojan
from app.parsers.protocols.anytls import parse_anytls
from app.parsers.protocols.hysteria import parse_hysteria
from app.parsers.protocols.tuic import parse_tuic
from app.parsers.protocols.mieru import parse_mieru
from app.parsers.clash_yaml import parse_clash_yaml
from app.parsers.detector import parse_proxy_url_list
from app.parsers.singbox_json import parse_singbox_json


# ── Base64 list ───────────────────────────────────────────────────────────────

def test_parse_base64_standard():
    raw = "ss://aes-256-gcm:password@127.0.0.1:8388#test"
    encoded = base64.b64encode(raw.encode())
    nodes = parse_base64_list(encoded)
    assert len(nodes) == 1
    assert nodes[0]["name"] == "test"


def test_parse_base64_url_safe_no_padding():
    raw = "trojan://pass@10.0.0.1:443?sni=example.com#mynode"
    encoded = base64.urlsafe_b64encode(raw.encode()).rstrip(b"=")
    nodes = parse_base64_list(encoded)
    assert len(nodes) == 1


# ── SS protocol ──────────────────────────────────────────────────────────────

def test_parse_ss_basic():
    uri = "ss://YWVzLTI1Ni1nY206cGFzc3dvcmQ=@example.com:8388#HK Node"
    node = parse_ss(uri)
    assert node is not None
    assert node["server"] == "example.com"
    assert node["port"] == 8388
    assert node["name"] == "HK Node"


def test_parse_ss_plaintext():
    uri = "ss://chacha20-ietf-poly1305:mypassword@example.com:443#JP"
    node = parse_ss(uri)
    assert node is not None
    assert node["cipher"] == "chacha20-ietf-poly1305"
    assert node["password"] == "mypassword"


def test_parse_ss_sip002_plugin_and_percent_encoded_password():
    userinfo = base64.urlsafe_b64encode(
        b"2022-blake3-aes-128-gcm:secret/key"
    ).decode().rstrip("=")
    uri = (
        f"ss://{userinfo}@example.com:443/?"
        "plugin=obfs-local%3Bobfs%3Dtls%3Bobfs-host%3Dcdn.example.com#SS"
    )
    node = parse_ss(uri)
    assert node["password"] == "secret/key"
    assert node["raw"]["plugin"] == "obfs"
    assert node["raw"]["plugin-opts"] == {
        "mode": "tls",
        "host": "cdn.example.com",
    }


# ── VLESS protocol ───────────────────────────────────────────────────────────

def test_parse_vless_basic():
    uri = "vless://550e8400-e29b-41d4-a716-446655440000@example.com:443?encryption=none&security=tls&sni=example.com#US Test"
    node = parse_vless(uri)
    assert node is not None
    assert node["uuid"] == "550e8400-e29b-41d4-a716-446655440000"
    assert node["server"] == "example.com"
    assert node["port"] == 443
    assert node["name"] == "US Test"


def test_parse_vless_reality_preserves_connection_fields():
    uri = (
        "vless://550e8400-e29b-41d4-a716-446655440000@example.com:443"
        "?encryption=none&security=reality&flow=xtls-rprx-vision"
        "&sni=www.example.com&fp=chrome&pbk=public-key&sid=abcd"
        "&alpn=h2%2Chttp%2F1.1&packetEncoding=xudp#Reality"
    )
    node = parse_vless(uri)
    raw = node["raw"]
    assert raw["flow"] == "xtls-rprx-vision"
    assert raw["encryption"] == "none"
    assert raw["packet-encoding"] == "xudp"
    assert raw["alpn"] == ["h2", "http/1.1"]
    assert raw["client-fingerprint"] == "chrome"
    assert raw["reality-opts"] == {
        "public-key": "public-key",
        "short-id": "abcd",
    }


def test_parse_vmess_standard_uri_with_websocket_tls():
    uri = (
        "vmess://550e8400-e29b-41d4-a716-446655440000@example.com:443"
        "?encryption=auto&security=tls&type=ws&host=cdn.example.com"
        "&path=%2Fws&sni=www.example.com&fp=chrome#VMess"
    )
    node = parse_vmess(uri)
    assert node["raw"]["tls"] is True
    assert node["raw"]["ws-opts"]["path"] == "/ws"
    assert node["raw"]["ws-opts"]["headers"]["Host"] == "cdn.example.com"
    assert node["raw"]["client-fingerprint"] == "chrome"


# ── Trojan protocol ──────────────────────────────────────────────────────────

def test_parse_trojan_basic():
    uri = "trojan://mypassword@example.com:443?sni=example.com#SG Node"
    node = parse_trojan(uri)
    assert node is not None
    assert node["password"] == "mypassword"
    assert node["server"] == "example.com"
    assert node["name"] == "SG Node"


def test_parse_trojan_reality_and_grpc():
    uri = (
        "trojan://password@example.com:443?security=reality&sni=www.example.com"
        "&fp=chrome&pbk=public-key&sid=abcd&type=grpc"
        "&serviceName=tunnel#Trojan"
    )
    node = parse_trojan(uri)
    assert node["raw"]["reality-opts"]["public-key"] == "public-key"
    assert node["raw"]["grpc-opts"]["grpc-service-name"] == "tunnel"


def test_parse_anytls_hysteria2_tuic_and_mieru_links():
    anytls = parse_anytls(
        "anytls://secret@example.com:443?sni=www.example.com"
        "&insecure=1&alpn=h2%2Chttp%2F1.1#AnyTLS"
    )
    assert anytls["raw"]["password"] == "secret"
    assert anytls["raw"]["skip-cert-verify"] is True

    hysteria2 = parse_hysteria(
        "hy2://secret@example.com:443,8443-8450/?obfs=salamander"
        "&obfs-password=obfs-secret&sni=www.example.com&insecure=1#HY2"
    )
    assert hysteria2["type"] == "hysteria2"
    assert hysteria2["raw"]["ports"] == "443,8443-8450"
    assert hysteria2["raw"]["obfs-password"] == "obfs-secret"

    hysteria = parse_hysteria(
        "hysteria://example.com:443?auth=hy1-secret&protocol=udp"
        "&upmbps=30&downmbps=100&sni=www.example.com#HY1"
    )
    assert hysteria["type"] == "hysteria"
    assert hysteria["raw"]["auth-str"] == "hy1-secret"
    assert hysteria["raw"]["protocol"] == "udp"

    tuic = parse_tuic(
        "tuic://550e8400-e29b-41d4-a716-446655440000:secret@example.com:443"
        "?congestion_control=bbr&udp_relay_mode=native&sni=www.example.com#TUIC"
    )
    assert tuic["raw"]["uuid"] == "550e8400-e29b-41d4-a716-446655440000"
    assert tuic["raw"]["congestion-controller"] == "bbr"

    mieru = parse_mieru(
        "mierus://user:secret@example.com?profile=default"
        "&port=443&protocol=TCP&multiplexing=MULTIPLEXING_LOW#Mieru"
    )
    assert len(mieru) == 1
    assert mieru[0]["raw"]["transport"] == "TCP"
    assert mieru[0]["raw"]["username"] == "user"


def test_detector_dispatches_new_protocol_links_and_flattens_mieru_bindings():
    nodes = parse_proxy_url_list([
        "anytls://secret@any.example.com:443#AnyTLS",
        "hy2://secret@hy.example.com:443#HY2",
        (
            "mierus://user:secret@mieru.example.com?profile=default"
            "&port=443&protocol=TCP&port=8443-8450&protocol=UDP#Mieru"
        ),
    ])
    assert [node["type"] for node in nodes] == [
        "anytls",
        "hysteria2",
        "mieru",
        "mieru",
    ]


# ── Clash YAML ───────────────────────────────────────────────────────────────

CLASH_YAML = """\
proxies:
  - name: HK-01
    type: ss
    server: hk.example.com
    port: 8388
    cipher: aes-256-gcm
    password: secret
  - name: JP-01
    type: vmess
    server: jp.example.com
    port: 443
    uuid: 550e8400-e29b-41d4-a716-446655440000
    alterId: 0
    cipher: auto
"""


def test_extract_clash_proxies():
    nodes = parse_clash_yaml(CLASH_YAML.encode())
    assert len(nodes) == 2
    names = [n["name"] for n in nodes]
    assert "HK-01" in names
    assert "JP-01" in names


def test_parse_sing_box_reality_and_new_protocols_without_field_loss():
    config = {
        "outbounds": [
            {
                "type": "vless",
                "tag": "Reality",
                "server": "example.com",
                "server_port": 443,
                "uuid": "test-uuid",
                "flow": "xtls-rprx-vision",
                "packet_encoding": "xudp",
                "tls": {
                    "enabled": True,
                    "server_name": "www.example.com",
                    "alpn": ["h2"],
                    "utls": {"enabled": True, "fingerprint": "chrome"},
                    "reality": {
                        "enabled": True,
                        "public_key": "public-key",
                        "short_id": "abcd",
                    },
                },
            },
            {
                "type": "hysteria2",
                "tag": "HY2",
                "server": "hy.example.com",
                "server_port": 443,
                "server_ports": [443, "8443:8450"],
                "password": "secret",
                "obfs": {"type": "salamander", "password": "obfs-secret"},
                "tls": {"enabled": True, "server_name": "hy.example.com"},
            },
            {
                "type": "anytls",
                "tag": "AnyTLS",
                "server": "any.example.com",
                "server_port": 443,
                "password": "secret",
                "tls": {"enabled": True, "server_name": "any.example.com"},
                "future_field": {"must": "survive"},
            },
        ],
    }
    nodes = parse_singbox_json(json.dumps(config).encode())
    reality = next(node for node in nodes if node["name"] == "Reality")
    assert reality["raw"]["flow"] == "xtls-rprx-vision"
    assert reality["raw"]["packet-encoding"] == "xudp"
    assert reality["raw"]["reality-opts"]["public-key"] == "public-key"
    hy2 = next(node for node in nodes if node["name"] == "HY2")
    assert hy2["raw"]["ports"] == "443,8443-8450"
    anytls = next(node for node in nodes if node["name"] == "AnyTLS")
    assert anytls["sing_box_raw"]["future_field"] == {"must": "survive"}
