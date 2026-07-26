"""Tests for the Redis-backed subscription cache."""

from app.services import subscription_cache


class _FakeRedis:
    def __init__(self):
        self.values = {}
        self.expiries = {}

    def get(self, key):
        return self.values.get(key)

    def setex(self, key, ttl, value):
        self.values[key] = value
        self.expiries[key] = ttl

    def delete(self, *keys):
        for key in keys:
            self.values.pop(key, None)
            self.expiries.pop(key, None)

    def scan_iter(self, match):
        prefix = match.removesuffix("*")
        return (key for key in list(self.values) if key.startswith(prefix))


def test_cache_set_get_and_expiry(monkeypatch):
    fake_redis = _FakeRedis()
    monkeypatch.setattr(subscription_cache, "_get_client", lambda: fake_redis)
    monkeypatch.setenv("REDIS_KEY_PREFIX", "test")

    assert subscription_cache.set_cached_output_subscription(
        "conv_1",
        "proxies: []",
        900,
    )
    assert subscription_cache.get_cached_output_subscription("conv_1") == "proxies: []"
    assert fake_redis.expiries["test:output-subscription:v2:conv_1"] == 900


def test_output_cache_is_scoped_by_rule_and_template_hash(monkeypatch):
    fake_redis = _FakeRedis()
    monkeypatch.setattr(subscription_cache, "_get_client", lambda: fake_redis)
    monkeypatch.setenv("REDIS_KEY_PREFIX", "test")

    subscription_cache.set_cached_output_subscription(
        "conv_1",
        "old config",
        900,
        "old-definition",
    )

    assert (
        subscription_cache.get_cached_output_subscription(
            "conv_1",
            "old-definition",
        )
        == "old config"
    )
    assert (
        subscription_cache.get_cached_output_subscription(
            "conv_1",
            "new-definition",
        )
        is None
    )


def test_bulk_invalidation_only_deletes_subscription_configs(monkeypatch):
    fake_redis = _FakeRedis()
    fake_redis.values = {
        "test:output-subscription:v1:conv_1": "one",
        "test:output-subscription:v2:conv_2:new-definition": "two",
        "test:source-nodes:v1:src_1": '[{"name":"one"}]',
        "test:other:key": "keep",
    }
    monkeypatch.setattr(subscription_cache, "_get_client", lambda: fake_redis)
    monkeypatch.setenv("REDIS_KEY_PREFIX", "test")

    assert subscription_cache.invalidate_all_cached_output_subscriptions()
    assert fake_redis.values == {
        "test:source-nodes:v1:src_1": '[{"name":"one"}]',
        "test:other:key": "keep",
    }


def test_source_node_cache_is_json_and_has_independent_expiry(monkeypatch):
    fake_redis = _FakeRedis()
    monkeypatch.setattr(subscription_cache, "_get_client", lambda: fake_redis)
    monkeypatch.setenv("REDIS_KEY_PREFIX", "test")
    nodes = [{"name": "香港 01", "type": "vless"}]

    assert subscription_cache.set_cached_source_nodes("src_1", nodes, 600)
    assert subscription_cache.get_cached_source_nodes("src_1") == nodes
    assert fake_redis.expiries["test:source-nodes:v1:src_1"] == 600
