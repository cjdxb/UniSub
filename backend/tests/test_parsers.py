"""Tests for subscription parsers."""
import base64
import pytest

from app.parsers.base64_list import parse_base64_list
from app.parsers.protocols.ss import parse_ss
from app.parsers.protocols.vmess import parse_vmess
from app.parsers.protocols.vless import parse_vless
from app.parsers.protocols.trojan import parse_trojan
from app.parsers.clash_yaml import parse_clash_yaml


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


# ── VLESS protocol ───────────────────────────────────────────────────────────

def test_parse_vless_basic():
    uri = "vless://550e8400-e29b-41d4-a716-446655440000@example.com:443?encryption=none&security=tls&sni=example.com#US Test"
    node = parse_vless(uri)
    assert node is not None
    assert node["uuid"] == "550e8400-e29b-41d4-a716-446655440000"
    assert node["server"] == "example.com"
    assert node["port"] == 443
    assert node["name"] == "US Test"


# ── Trojan protocol ──────────────────────────────────────────────────────────

def test_parse_trojan_basic():
    uri = "trojan://mypassword@example.com:443?sni=example.com#SG Node"
    node = parse_trojan(uri)
    assert node is not None
    assert node["password"] == "mypassword"
    assert node["server"] == "example.com"
    assert node["name"] == "SG Node"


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
