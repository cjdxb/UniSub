"""Tests for the configurable public site URL."""

import pytest
from pydantic import ValidationError

from app.schemas.admin import UpdateSystemSettingsSchema
from app.services.setup_service import resolve_site_base_url


def test_resolve_site_base_url_prefers_configured_value():
    assert (
        resolve_site_base_url("https://subscriptions.example.com", "http://127.0.0.1:5000/")
        == "https://subscriptions.example.com"
    )


def test_resolve_site_base_url_falls_back_to_request_origin():
    assert resolve_site_base_url("", "http://127.0.0.1:5000/") == "http://127.0.0.1:5000"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("https://example.com/", "https://example.com"),
        ("http://192.168.1.10:8080", "http://192.168.1.10:8080"),
        ("", ""),
    ],
)
def test_site_url_validation_normalizes_supported_values(value, expected):
    assert UpdateSystemSettingsSchema(siteUrl=value).siteUrl == expected


@pytest.mark.parametrize(
    "value",
    [
        "example.com",
        "ftp://example.com",
        "https://example.com/path",
        "https://user:password@example.com",
    ],
)
def test_site_url_validation_rejects_unsupported_values(value):
    with pytest.raises(ValidationError):
        UpdateSystemSettingsSchema(siteUrl=value)
