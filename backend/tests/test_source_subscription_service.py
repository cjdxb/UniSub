"""Tests for source subscription URL updates."""

from types import SimpleNamespace

from app.services import source_subscription_service


class _FakeSession:
    def __init__(self):
        self.commits = 0

    def commit(self):
        self.commits += 1


def test_update_url_replaces_hash_ciphertext_and_display(monkeypatch):
    source = SimpleNamespace(
        id="src_test",
        name="source",
        user_agent=None,
        enabled=True,
        source_url_hash="old-hash",
        source_url_encrypted="old-ciphertext",
        url_display="https://old.example/...old",
    )
    fake_session = _FakeSession()
    new_url = "https://new.example/api/sub?token=new-token"

    monkeypatch.setattr(source_subscription_service, "db_session", fake_session)
    monkeypatch.setattr(source_subscription_service, "check_url", lambda _url: None)
    monkeypatch.setattr(
        source_subscription_service,
        "encrypt_url",
        lambda url: f"encrypted:{url}",
    )
    invalidated = []
    monkeypatch.setattr(
        source_subscription_service,
        "invalidate_cached_source_nodes",
        invalidated.append,
    )

    updated = source_subscription_service.update_source_subscription(
        source,
        {"url": new_url},
    )

    assert updated.source_url_hash == source_subscription_service._hash_url(new_url)
    assert updated.source_url_encrypted == f"encrypted:{new_url}"
    assert updated.url_display == source_subscription_service._make_display(new_url)
    assert updated.url_display.startswith("https://new.example/")
    assert fake_session.commits == 1
    assert invalidated == ["src_test"]


def test_source_nodes_use_cache_without_fetch(monkeypatch):
    source = SimpleNamespace(
        id="src_test",
        source_url_encrypted="encrypted",
        user_agent=None,
        node_cache_ttl_seconds=86400,
    )
    cached_nodes = [{"name": "cached", "type": "ss"}]

    monkeypatch.setattr(
        source_subscription_service,
        "get_cached_source_nodes",
        lambda source_id: cached_nodes if source_id == "src_test" else None,
    )
    monkeypatch.setattr(
        source_subscription_service,
        "fetch_url",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("cache hit must not fetch")
        ),
    )

    nodes, cache_hit = source_subscription_service.get_or_fetch_source_nodes(source)

    assert nodes == cached_nodes
    assert cache_hit is True


def test_source_nodes_miss_fetches_parses_and_caches_with_own_ttl(monkeypatch):
    source = SimpleNamespace(
        id="src_test",
        source_url_encrypted="encrypted",
        user_agent="test-agent",
        node_cache_ttl_seconds=600,
    )
    nodes = [{"name": "fresh", "type": "vless"}]
    cached = []

    monkeypatch.setattr(
        source_subscription_service,
        "get_cached_source_nodes",
        lambda _source_id: None,
    )
    monkeypatch.setattr(
        source_subscription_service,
        "get_url",
        lambda _source: "https://example.com/sub",
    )
    monkeypatch.setattr(
        source_subscription_service,
        "fetch_url",
        lambda url, user_agent: (
            "raw" if (url, user_agent) == (
                "https://example.com/sub", "test-agent"
            ) else None
        ),
    )
    monkeypatch.setattr(
        source_subscription_service,
        "detect_and_parse",
        lambda raw: nodes if raw == "raw" else [],
    )
    monkeypatch.setattr(
        source_subscription_service,
        "set_cached_source_nodes",
        lambda source_id, value, ttl: cached.append((source_id, value, ttl)),
    )

    result, cache_hit = source_subscription_service.get_or_fetch_source_nodes(source)

    assert result == nodes
    assert cache_hit is False
    assert cached == [("src_test", nodes, 600)]
