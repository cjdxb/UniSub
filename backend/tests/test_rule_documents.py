"""Regression tests for seed-backed rules and cache invalidation."""

from types import SimpleNamespace

from app.services import rule_service
from app.services.seed_loader import load_default_rule_seed, load_template_seeds


def test_initialization_seeds_are_external_and_valid():
    rule_service.validate_rule_content(load_default_rule_seed())
    assert set(load_template_seeds()) == {
        "clash",
        "clash_meta",
        "sing_box",
    }


def test_updating_rule_content_invalidates_bound_conversion_caches(monkeypatch):
    invalidated = []

    class FakeQuery:
        def filter(self, *_args):
            return self

        def all(self):
            return [("conv_a",), ("conv_b",)]

    class FakeSession:
        def __init__(self):
            self.commits = 0

        def commit(self):
            self.commits += 1

        def query(self, _model):
            return FakeQuery()

    fake_session = FakeSession()
    monkeypatch.setattr(rule_service, "db_session", fake_session)

    from app.services import subscription_cache

    monkeypatch.setattr(
        subscription_cache,
        "invalidate_cached_output_subscription",
        invalidated.append,
    )

    rule = SimpleNamespace(
        id="rule_test",
        name="测试规则",
        content="rules:\n  - MATCH,DIRECT\n",
        enabled=True,
    )
    rule_service.update_rule(
        rule,
        {"content": "rules:\n  - DOMAIN-SUFFIX,example.com,DIRECT\n  - MATCH,DIRECT\n"},
    )

    assert fake_session.commits == 1
    assert invalidated == ["conv_a", "conv_b"]
