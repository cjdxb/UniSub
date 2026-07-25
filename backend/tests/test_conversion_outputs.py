"""Tests for cached preview, download, and forced refresh output."""

from types import SimpleNamespace

from flask import Flask

from app.api import conversions
from app.services import auth_service


def test_preview_download_use_cache_path_and_refresh_is_forced(monkeypatch):
    user = SimpleNamespace(id="user_test")
    conversion = SimpleNamespace(
        id="conv_test",
        user_id=user.id,
        name="即时订阅",
        output_format="clash_meta",
        last_yaml="cached config",
        last_node_names='["node"]',
        node_count=1,
        last_success_at=None,
    )
    calls = []

    def fake_get_or_generate(conv, action, force=False):
        calls.append((action, force))
        return f"cached {action}", conv.output_format, conv.name

    monkeypatch.setattr(auth_service, "get_current_user", lambda: user)
    monkeypatch.setattr(conversions, "get_current_user", lambda: user)
    monkeypatch.setattr(conversions, "_get_or_404", lambda _id, _user_id: conversion)
    monkeypatch.setattr(conversions, "get_config_value", lambda _key, default: default)
    monkeypatch.setattr(
        conversions,
        "get_or_generate_config",
        fake_get_or_generate,
    )

    app = Flask(__name__)
    app.secret_key = "test"
    app.register_blueprint(conversions.bp)
    client = app.test_client()

    preview_response = client.get("/api/conversions/conv_test/preview")
    download_response = client.get("/api/conversions/conv_test/download")
    refresh_response = client.post("/api/conversions/conv_test/refresh")

    assert preview_response.status_code == 200
    assert preview_response.get_json()["data"]["content"] == "cached preview"
    assert download_response.status_code == 200
    assert download_response.get_data(as_text=True) == "cached download"
    assert refresh_response.status_code == 200
    assert calls == [
        ("preview", False),
        ("download", False),
        ("manual_refresh", True),
    ]
