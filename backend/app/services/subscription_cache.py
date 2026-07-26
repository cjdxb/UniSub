"""Redis-backed caches for parsed source nodes and generated outputs."""
import json
import logging
import os

import redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)

_client = None
_client_url = None
_unavailable_reported = False


def _get_client():
    """Return a shared Redis client, or None when Redis is disabled."""
    global _client, _client_url

    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0").strip()
    if not redis_url:
        return None
    if _client is None or _client_url != redis_url:
        _client = redis.Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
            health_check_interval=30,
        )
        _client_url = redis_url
    return _client


def _prefix() -> str:
    return os.environ.get("REDIS_KEY_PREFIX", "unisub").strip() or "unisub"


def _output_key(
    conversion_id: str,
    definition_hash: str | None = None,
) -> str:
    base_key = f"{_prefix()}:output-subscription:v2:{conversion_id}"
    return f"{base_key}:{definition_hash}" if definition_hash else base_key


def _source_nodes_key(source_id: str) -> str:
    return f"{_prefix()}:source-nodes:v1:{source_id}"


def _get(key: str):
    client = _get_client()
    if client is None:
        return None
    try:
        value = client.get(key)
        _report_available()
        return value
    except RedisError as exc:
        _report_unavailable("get", exc)
        return None


def _set(key: str, value: str, ttl_seconds: int) -> bool:
    ttl_seconds = int(ttl_seconds)
    if ttl_seconds <= 0:
        return False
    client = _get_client()
    if client is None:
        return False
    try:
        client.setex(key, ttl_seconds, value)
        _report_available()
        return True
    except RedisError as exc:
        _report_unavailable("set", exc)
        return False


def _delete(key: str) -> bool:
    client = _get_client()
    if client is None:
        return False
    try:
        client.delete(key)
        _report_available()
        return True
    except RedisError as exc:
        _report_unavailable("delete", exc)
        return False


def _delete_pattern(pattern: str) -> bool:
    client = _get_client()
    if client is None:
        return False
    try:
        keys = []
        for key in client.scan_iter(match=pattern):
            keys.append(key)
            if len(keys) >= 500:
                client.delete(*keys)
                keys.clear()
        if keys:
            client.delete(*keys)
        _report_available()
        return True
    except RedisError as exc:
        _report_unavailable("bulk delete", exc)
        return False


def _report_unavailable(operation: str, exc: RedisError):
    global _unavailable_reported
    if not _unavailable_reported:
        logger.warning(
            "Redis subscription cache unavailable during %s; continuing without cache: %s",
            operation,
            exc,
        )
        _unavailable_reported = True


def _report_available():
    global _unavailable_reported
    _unavailable_reported = False


def get_cached_output_subscription(
    conversion_id: str,
    definition_hash: str | None = None,
) -> str | None:
    """Return cached config text, or None on a miss/unavailable Redis."""
    return _get(_output_key(conversion_id, definition_hash))


def set_cached_output_subscription(
    conversion_id: str,
    content: str,
    ttl_seconds: int,
    definition_hash: str | None = None,
) -> bool:
    """Store config text with an expiry. Redis errors do not fail the request."""
    ttl_seconds = int(ttl_seconds)
    if ttl_seconds <= 0:
        invalidate_cached_output_subscription(conversion_id)
        return False
    return _set(
        _output_key(conversion_id, definition_hash),
        content,
        ttl_seconds,
    )


def invalidate_cached_output_subscription(conversion_id: str) -> bool:
    """Delete one generated config cache entry."""
    return _delete_pattern(f"{_output_key(conversion_id)}*")


def invalidate_all_cached_output_subscriptions() -> bool:
    """Delete all generated subscription configs in this UniSub namespace."""
    deleted_v2 = _delete_pattern(f"{_prefix()}:output-subscription:v2:*")
    deleted_v1 = _delete_pattern(f"{_prefix()}:output-subscription:v1:*")
    return deleted_v2 and deleted_v1


def get_cached_source_nodes(source_id: str) -> list[dict] | None:
    """Return parsed source nodes, discarding malformed cache entries."""
    value = _get(_source_nodes_key(source_id))
    if value is None:
        return None
    try:
        nodes = json.loads(value)
        if not isinstance(nodes, list) or not all(isinstance(node, dict) for node in nodes):
            raise ValueError("source node cache must contain a list of objects")
        return nodes
    except (TypeError, ValueError):
        logger.warning("Discarding malformed source node cache for src=%s", source_id)
        invalidate_cached_source_nodes(source_id)
        return None


def set_cached_source_nodes(
    source_id: str,
    nodes: list[dict],
    ttl_seconds: int,
) -> bool:
    """Store parsed nodes using the source subscription's own TTL."""
    return _set(
        _source_nodes_key(source_id),
        json.dumps(nodes, ensure_ascii=False, separators=(",", ":")),
        ttl_seconds,
    )


def invalidate_cached_source_nodes(source_id: str) -> bool:
    """Delete the parsed-node cache for one source subscription."""
    return _delete(_source_nodes_key(source_id))
