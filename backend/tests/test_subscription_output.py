"""Tests for subscription response filenames."""

from flask import Flask

from app.api import subscription_output
from app.services.output_formats import attachment_content_disposition


def test_attachment_filename_preserves_unicode_with_ascii_fallback():
    header = attachment_content_disposition("香港 节点", "yaml")

    assert 'filename="subscription.yaml"' in header
    assert "filename*=UTF-8''%E9%A6%99%E6%B8%AF%20%E8%8A%82%E7%82%B9.yaml" in header


def test_attachment_filename_removes_path_and_header_control_characters():
    header = attachment_content_disposition('../unsafe"\r\nname', "json")

    assert "\r" not in header
    assert "\n" not in header
    assert "/" not in header
    assert 'filename="unsafe_name.json"' in header


def test_public_subscription_uses_configured_subscription_name(monkeypatch):
    monkeypatch.setattr(
        subscription_output,
        "get_config_for_token",
        lambda _token: ("proxies: []\n", "clash_meta", "家庭网络"),
    )
    app = Flask(__name__)
    app.register_blueprint(subscription_output.bp)

    response = app.test_client().get("/sub/test-token")

    assert response.status_code == 200
    assert response.headers["Content-Disposition"].endswith(
        "filename*=UTF-8''%E5%AE%B6%E5%BA%AD%E7%BD%91%E7%BB%9C.yaml"
    )


def test_public_subscription_uses_output_format_extension(monkeypatch):
    monkeypatch.setattr(
        subscription_output,
        "get_config_for_token",
        lambda _token: ('{"outbounds":[]}', "sing_box", "Sing Box"),
    )
    app = Flask(__name__)
    app.register_blueprint(subscription_output.bp)

    response = app.test_client().get("/sub/test-token")

    assert response.status_code == 200
    assert 'filename="Sing_Box.json"' in response.headers["Content-Disposition"]
