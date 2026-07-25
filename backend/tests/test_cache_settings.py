"""Validation tests for independent source-node and output cache TTLs."""

import pytest
from pydantic import ValidationError

from app.schemas.admin import UpdateSystemSettingsSchema
from app.schemas.source_subscription import (
    CreateSourceSubscriptionSchema,
    UpdateSourceSubscriptionSchema,
)


@pytest.mark.parametrize("value", [0, 1, 86400])
def test_output_cache_ttl_accepts_supported_range(value):
    payload = UpdateSystemSettingsSchema(outputCacheTtlSeconds=value)
    assert payload.outputCacheTtlSeconds == value


@pytest.mark.parametrize("value", [-1, 86401])
def test_output_cache_ttl_rejects_values_outside_supported_range(value):
    with pytest.raises(ValidationError):
        UpdateSystemSettingsSchema(outputCacheTtlSeconds=value)


def test_source_node_cache_ttl_defaults_to_one_day():
    payload = CreateSourceSubscriptionSchema(
        name="source",
        url="https://example.com/sub",
    )
    assert payload.nodeCacheTtlSeconds == 86400


@pytest.mark.parametrize("value", [600, 86400, 604800])
def test_source_node_cache_ttl_accepts_supported_range(value):
    payload = UpdateSourceSubscriptionSchema(nodeCacheTtlSeconds=value)
    assert payload.nodeCacheTtlSeconds == value


@pytest.mark.parametrize("value", [599, 604801])
def test_source_node_cache_ttl_rejects_values_outside_supported_range(value):
    with pytest.raises(ValidationError):
        UpdateSourceSubscriptionSchema(nodeCacheTtlSeconds=value)
