"""Regression tests for conversion refresh failure handling."""

from types import SimpleNamespace

import pytest

from app.errors import ErrorCode
from app.services import conversion_service


class _FakeSession:
    def __init__(self):
        self.added = []
        self.commits = 0

    def add(self, value):
        self.added.append(value)

    def commit(self):
        self.commits += 1


class _FakeQuery:
    def __init__(self, value):
        self.value = value

    def filter(self, *_args):
        return self

    def first(self):
        return self.value


class _FakeQuerySession:
    def __init__(self, value):
        self.value = value

    def query(self, _model):
        return _FakeQuery(self.value)


def test_all_source_failures_preserve_last_successful_config(monkeypatch):
    source = SimpleNamespace(
        id="src_test",
        enabled=True,
        source_url_encrypted="unreadable",
        user_agent=None,
        last_fetch_at=None,
        last_error_code=None,
        last_error_message=None,
    )
    conversion = SimpleNamespace(
        id="conv_test",
        user_id="user_test",
        conversion_sources=[
            SimpleNamespace(sort_order=0, source_subscription=source)
        ],
        auto_rename_nodes=False,
        output_format="clash_meta",
        last_yaml="proxies:\n  - name: existing-node\n",
        node_count=1,
        last_node_names='["existing-node"]',
        last_success_at=None,
        last_refresh_at=None,
        last_error_code=None,
        last_error_message=None,
    )
    fake_session = _FakeSession()

    monkeypatch.setattr(conversion_service, "db_session", fake_session)
    monkeypatch.setattr(
        conversion_service,
        "_get_user_settings",
        lambda _user_id: {},
    )
    monkeypatch.setattr(
        conversion_service,
        "get_config_value",
        lambda _key, default=None: default,
    )
    monkeypatch.setattr(
        conversion_service,
        "get_or_fetch_source_nodes",
        lambda _source: (_ for _ in ()).throw(
            ValueError("Failed to decrypt URL: invalid token")
        ),
    )
    monkeypatch.setattr(
        conversion_service,
        "_write_log",
        lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(
        conversion_service,
        "get_config_value",
        lambda _key, default=None: default,
    )

    with pytest.raises(conversion_service.ConversionError) as exc_info:
        conversion_service.refresh_conversion(conversion)

    assert exc_info.value.code == ErrorCode.SERVER_ERROR
    assert conversion.last_yaml == "proxies:\n  - name: existing-node\n"
    assert conversion.node_count == 1
    assert conversion.last_node_names == '["existing-node"]'
    assert conversion.last_error_code == ErrorCode.SERVER_ERROR
    assert source.last_error_code == ErrorCode.SERVER_ERROR
    assert fake_session.commits == 1


def test_token_pull_uses_redis_cached_config(monkeypatch):
    conversion = SimpleNamespace(
        id="conv_test",
        user_id="user_test",
        name="test",
        status="active",
        token_expires_at=None,
        output_format="clash_meta",
        last_yaml="cached config",
        last_success_at=conversion_service._utcnow(),
        node_count=1,
    )
    fake_session = _FakeQuerySession(conversion)
    fake_session.commits = 0
    fake_session.added = []
    fake_session.add = lambda value: fake_session.added.append(value)
    fake_session.commit = lambda: setattr(
        fake_session, "commits", fake_session.commits + 1
    )

    monkeypatch.setattr(
        conversion_service, "db_session", fake_session
    )
    monkeypatch.setattr(conversion_service, "hash_token", lambda _token: "hash")
    monkeypatch.setattr(
        conversion_service,
        "get_cached_output_subscription",
        lambda _conversion_id, _definition_hash: "redis cached config",
    )
    monkeypatch.setattr(
        conversion_service,
        "_resolve_generation_definitions",
        lambda _conversion: ("rules", "template", "definition-hash"),
    )
    monkeypatch.setattr(
        conversion_service,
        "refresh_conversion",
        lambda *_args, **_kwargs: pytest.fail("cache hit must not regenerate"),
    )
    monkeypatch.setattr(
        conversion_service,
        "_write_log",
        lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(
        conversion_service,
        "get_config_value",
        lambda _key, default=None: default,
    )

    result = conversion_service.get_config_for_token("token")

    assert result[0] == "redis cached config"
    assert fake_session.commits == 1


def test_expired_redis_cache_regenerates_and_sets_new_ttl(monkeypatch):
    conversion = SimpleNamespace(
        id="conv_test",
        name="test",
        output_format="clash_meta",
        last_yaml="database fallback",
        node_count=1,
    )
    cached = []

    def fake_refresh(conv, action, generation_definitions=None):
        assert action == "token_pull"
        assert generation_definitions == (
            "rules",
            "template",
            "definition-hash",
        )
        conv.last_yaml = "new config"
        return conv

    monkeypatch.setattr(
        conversion_service,
        "get_cached_output_subscription",
        lambda _conversion_id, _definition_hash: None,
    )
    monkeypatch.setattr(
        conversion_service,
        "_resolve_generation_definitions",
        lambda _conversion: ("rules", "template", "definition-hash"),
    )
    monkeypatch.setattr(conversion_service, "refresh_conversion", fake_refresh)
    monkeypatch.setattr(
        conversion_service,
        "get_config_value",
        lambda key, default=None: (
            900 if key == "output_cache_ttl_seconds" else default
        ),
    )
    monkeypatch.setattr(
        conversion_service,
        "set_cached_output_subscription",
        lambda conversion_id, content, ttl, definition_hash: cached.append(
            (conversion_id, content, ttl, definition_hash)
        ),
    )

    result = conversion_service.get_or_generate_config(
        conversion,
        action="token_pull",
    )

    assert result[0] == "new config"
    assert cached == [
        ("conv_test", "new config", 900, "definition-hash")
    ]


def test_disabled_output_cache_skips_read_and_write(monkeypatch):
    conversion = SimpleNamespace(
        id="conv_test",
        name="test",
        output_format="clash_meta",
        last_yaml=None,
        node_count=0,
    )
    calls = []

    def fake_refresh(conv, action, generation_definitions=None):
        calls.append(("generate", action))
        conv.last_yaml = "fresh config"
        return conv

    monkeypatch.setattr(
        conversion_service,
        "get_config_value",
        lambda key, default=None: (
            0 if key == "output_cache_ttl_seconds" else default
        ),
    )
    monkeypatch.setattr(
        conversion_service,
        "_resolve_generation_definitions",
        lambda _conversion: ("rules", "template", "definition-hash"),
    )
    monkeypatch.setattr(
        conversion_service,
        "get_cached_output_subscription",
        lambda _id: pytest.fail("disabled cache must not be read"),
    )
    monkeypatch.setattr(conversion_service, "refresh_conversion", fake_refresh)
    monkeypatch.setattr(
        conversion_service,
        "set_cached_output_subscription",
        lambda *_args: pytest.fail("disabled cache must not be written"),
    )
    result = conversion_service.get_or_generate_config(
        conversion,
        action="preview",
    )

    assert result[0] == "fresh config"
    assert calls == [("generate", "preview")]


def test_missing_database_rule_fails_without_code_fallback(monkeypatch):
    session = SimpleNamespace(get=lambda _model, _rule_id: None)
    monkeypatch.setattr(conversion_service, "db_session", session)

    with pytest.raises(conversion_service.ConversionError) as exc_info:
        conversion_service._resolve_rule_content(
            SimpleNamespace(rule_id="missing")
        )

    assert exc_info.value.code == ErrorCode.CONFIG_VALIDATION_FAILED
    assert "No enabled subscription rule" in str(exc_info.value)


def test_invalid_database_rule_fails_without_code_fallback(monkeypatch):
    invalid_rule = SimpleNamespace(
        enabled=True,
        content="rules:\n  - MATCH,undefined\n",
    )
    session = SimpleNamespace(get=lambda _model, _rule_id: invalid_rule)
    monkeypatch.setattr(conversion_service, "db_session", session)

    with pytest.raises(conversion_service.ConversionError) as exc_info:
        conversion_service._resolve_rule_content(
            SimpleNamespace(rule_id="invalid")
        )

    assert exc_info.value.code == ErrorCode.CONFIG_VALIDATION_FAILED
    assert "Stored subscription rule is invalid" in str(exc_info.value)


@pytest.mark.parametrize(
    "error_code",
    [
        ErrorCode.CONFIG_VALIDATION_FAILED,
        ErrorCode.YAML_GENERATE_FAILED,
    ],
)
def test_token_pull_never_serves_stale_config_for_definition_errors(
    monkeypatch,
    error_code,
):
    conversion = SimpleNamespace(
        id="conv_test",
        name="test",
        status="active",
        token_expires_at=None,
        output_format="clash_meta",
        last_yaml="stale config",
    )
    monkeypatch.setattr(
        conversion_service,
        "db_session",
        _FakeQuerySession(conversion),
    )
    monkeypatch.setattr(conversion_service, "hash_token", lambda _token: "hash")
    monkeypatch.setattr(
        conversion_service,
        "get_or_generate_config",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            conversion_service.ConversionError(error_code, "definition error")
        ),
    )
    monkeypatch.setattr(
        conversion_service,
        "get_config_value",
        lambda _key, default=None: True,
    )

    with pytest.raises(conversion_service.ConversionError) as exc_info:
        conversion_service.get_config_for_token("token")

    assert exc_info.value.code == error_code


@pytest.mark.parametrize(
    ("stored_hash", "should_fallback"),
    [
        ("current-definition", True),
        ("previous-definition", False),
    ],
)
def test_token_pull_only_serves_stale_config_for_same_definitions(
    monkeypatch,
    stored_hash,
    should_fallback,
):
    conversion = SimpleNamespace(
        id="conv_test",
        name="test",
        status="active",
        token_expires_at=None,
        output_format="clash_meta",
        last_yaml="stale config",
        last_definition_hash=stored_hash,
    )
    monkeypatch.setattr(
        conversion_service,
        "db_session",
        _FakeQuerySession(conversion),
    )
    monkeypatch.setattr(conversion_service, "hash_token", lambda _token: "hash")
    monkeypatch.setattr(
        conversion_service,
        "get_or_generate_config",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            conversion_service.ConversionError(
                ErrorCode.FETCH_TIMEOUT,
                "source timeout",
            )
        ),
    )
    monkeypatch.setattr(
        conversion_service,
        "_resolve_generation_definitions",
        lambda _conversion: ("rules", "template", "current-definition"),
    )
    monkeypatch.setattr(
        conversion_service,
        "get_config_value",
        lambda _key, default=None: True,
    )

    if should_fallback:
        assert conversion_service.get_config_for_token("token")[0] == "stale config"
    else:
        with pytest.raises(conversion_service.ConversionError) as exc_info:
            conversion_service.get_config_for_token("token")
        assert exc_info.value.code == ErrorCode.FETCH_TIMEOUT
