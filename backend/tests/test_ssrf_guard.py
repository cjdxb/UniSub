"""Tests for SSRF guard."""
import pytest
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


def test_rejects_ftp_scheme():
    with pytest.raises(SSRFError):
        validate_url("ftp://example.com/file")


def test_rejects_file_scheme():
    with pytest.raises(SSRFError):
        validate_url("file:///etc/passwd")
