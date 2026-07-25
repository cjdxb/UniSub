"""Tests for SSRF guard."""
import socket

import pytest
from app.errors import ErrorCode
from app.services.ssrf_guard import SSRFError, check_url as validate_url


def test_allows_https():
    # Should not raise for a legitimate public URL (DNS resolution may fail in CI)
    try:
        validate_url("https://example.com/subscribe")
    except SSRFError:
        pytest.skip("DNS resolution unavailable in this environment")


def test_rejects_http_localhost():
    with pytest.raises(SSRFError):
        validate_url("http://localhost/sub")


def test_rejects_ip_loopback():
    with pytest.raises(SSRFError):
        validate_url("http://127.0.0.1/sub")


def test_rejects_private_10():
    with pytest.raises(SSRFError):
        validate_url("http://10.0.0.1/sub")


def test_rejects_private_192():
    with pytest.raises(SSRFError):
        validate_url("http://192.168.1.1/sub")


def test_rejects_link_local():
    with pytest.raises(SSRFError):
        validate_url("http://169.254.169.254/latest/meta-data/")


def test_allows_domain_resolved_to_mihomo_fake_ip(monkeypatch):
    def fake_getaddrinfo(host, port):
        assert host == "subscription.example.com"
        return [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("198.18.10.20", 0),
            )
        ]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)

    assert (
        validate_url("https://subscription.example.com/sub?token=secret")
        == "https://subscription.example.com/sub?token=secret"
    )


def test_rejects_literal_mihomo_fake_ip():
    with pytest.raises(SSRFError) as exc_info:
        validate_url("http://198.18.10.20/sub")

    assert exc_info.value.code == ErrorCode.BLOCKED_PRIVATE_HOST


def test_rejects_ftp_scheme():
    with pytest.raises(SSRFError):
        validate_url("ftp://example.com/file")


def test_rejects_file_scheme():
    with pytest.raises(SSRFError):
        validate_url("file:///etc/passwd")
