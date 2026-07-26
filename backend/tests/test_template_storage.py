"""Runtime output templates must come from valid database records."""

from types import SimpleNamespace

import pytest

from app.services import template_service
from app.services.template_service import TemplateValidationError


def test_missing_database_template_fails_without_seed_fallback(monkeypatch):
    monkeypatch.setattr(
        template_service,
        "db_session",
        SimpleNamespace(get=lambda _model, _key: None),
    )

    with pytest.raises(TemplateValidationError, match="not configured"):
        template_service.get_template("clash_meta")


def test_invalid_database_template_fails_without_seed_fallback(monkeypatch):
    monkeypatch.setattr(
        template_service,
        "db_session",
        SimpleNamespace(
            get=lambda _model, _key: SimpleNamespace(value="invalid: [")
        ),
    )

    with pytest.raises(TemplateValidationError, match="YAML syntax error"):
        template_service.get_template("clash_meta")


def test_valid_database_template_is_returned(monkeypatch):
    content = "mixed-port: 7890\n"
    monkeypatch.setattr(
        template_service,
        "db_session",
        SimpleNamespace(
            get=lambda _model, _key: SimpleNamespace(value=content)
        ),
    )

    assert template_service.get_template("clash") == content


def test_updating_template_invalidates_all_output_caches(monkeypatch):
    saved = []
    invalidated = []
    monkeypatch.setattr(
        template_service,
        "set_config_value",
        lambda key, content: saved.append((key, content)),
    )
    from app.services import subscription_cache

    monkeypatch.setattr(
        subscription_cache,
        "invalidate_all_cached_output_subscriptions",
        lambda: invalidated.append(True),
    )

    content = "mixed-port: 7891\n"
    template_service.update_template(content, "clash")

    assert saved == [("system_output_template_clash", content)]
    assert invalidated == [True]
