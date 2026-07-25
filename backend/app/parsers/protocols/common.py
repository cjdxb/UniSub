"""Shared helpers for URI-based proxy protocol parsers."""
from __future__ import annotations

from collections.abc import Callable
from urllib.parse import ParseResult


def first_param(params: dict[str, list[str]], *keys: str, default: str = "") -> str:
    """Return the first value for the first present query-string key."""
    for key in keys:
        values = params.get(key)
        if values:
            return values[0]
    return default


def bool_param(params: dict[str, list[str]], *keys: str, default: bool = False) -> bool:
    """Parse the common boolean spellings used by proxy share links."""
    value = first_param(params, *keys)
    if value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def csv_param(params: dict[str, list[str]], *keys: str) -> list[str]:
    """Parse a comma-separated query-string field."""
    value = first_param(params, *keys)
    return [item.strip() for item in value.split(",") if item.strip()]


def port_spec(parsed: ParseResult, default: int = 443) -> tuple[int, str]:
    """Return a usable primary port and an optional port-hopping expression."""
    try:
        return parsed.port or default, ""
    except ValueError:
        netloc = parsed.netloc.rsplit("@", 1)[-1]
        if netloc.startswith("["):
            suffix = netloc.split("]", 1)[1].lstrip(":")
        else:
            suffix = netloc.rsplit(":", 1)[-1]
        candidates = [
            part.split("-", 1)[0]
            for part in suffix.split(",")
            if part.split("-", 1)[0].isdigit()
        ]
        primary = int(candidates[0]) if candidates else default
        return primary, suffix


def add_tls_fields(
    raw: dict,
    params: dict[str, list[str]],
    *,
    security: str,
    server_name: str,
    fingerprint: str,
) -> None:
    """Add Clash/Mihomo-compatible TLS fields from URI query parameters."""
    tls_enabled = security in {"tls", "xtls", "reality"}
    raw["tls"] = tls_enabled
    if server_name:
        raw["servername"] = server_name
    if fingerprint:
        raw["client-fingerprint"] = fingerprint

    alpn = csv_param(params, "alpn")
    if alpn:
        raw["alpn"] = alpn
    if bool_param(params, "allowInsecure", "insecure", "skip-cert-verify"):
        raw["skip-cert-verify"] = True

    if security == "reality":
        reality_opts = {
            "public-key": first_param(params, "pbk"),
            "short-id": first_param(params, "sid"),
        }
        if first_param(params, "pqv"):
            reality_opts["mldsa65-verify"] = first_param(params, "pqv")
        raw["reality-opts"] = reality_opts
        raw["tls"] = True


def add_transport_fields(
    raw: dict,
    network: str,
    get_value: Callable[[str, str], str],
) -> str:
    """
    Add common Clash/Mihomo transport fields.

    ``get_value`` receives ``(key, default)`` so callers can source values from
    either URI parameters or legacy VMess JSON.
    """
    normalized = (network or "tcp").lower()
    if normalized == "kcp":
        normalized = "mkcp"
    raw["network"] = normalized

    if normalized == "ws":
        opts = {
            "path": get_value("path", "/"),
            "headers": {},
        }
        host = get_value("host", "")
        if host:
            opts["headers"]["Host"] = host
        early_data = get_value("maxEarlyData", "") or get_value("ed", "")
        if early_data:
            try:
                opts["max-early-data"] = int(early_data)
            except (TypeError, ValueError):
                pass
        early_header = get_value("earlyDataHeaderName", "")
        if early_header:
            opts["early-data-header-name"] = early_header
        raw["ws-opts"] = opts
    elif normalized == "grpc":
        raw["grpc-opts"] = {
            "grpc-service-name": (
                get_value("serviceName", "")
                or get_value("service_name", "")
                or get_value("path", "")
            ),
        }
    elif normalized == "http":
        path = get_value("path", "/")
        host = get_value("host", "")
        opts = {"path": [path] if isinstance(path, str) else path}
        if host:
            opts["headers"] = {"Host": [host]}
        raw["http-opts"] = opts
    elif normalized == "h2":
        opts = {"path": get_value("path", "/")}
        host = get_value("host", "")
        if host:
            opts["host"] = [host] if isinstance(host, str) else host
        raw["h2-opts"] = opts
    elif normalized == "xhttp":
        opts = {
            "path": get_value("path", "/"),
        }
        for source_key, target_key in (
            ("host", "host"),
            ("mode", "mode"),
        ):
            value = get_value(source_key, "")
            if value:
                opts[target_key] = value
        raw["xhttp-opts"] = opts
    elif normalized == "mkcp":
        opts = {}
        seed = get_value("seed", "")
        header_type = get_value("headerType", "")
        if seed:
            opts["seed"] = seed
        if header_type:
            opts["header"] = header_type
        if opts:
            raw["mkcp-opts"] = opts

    return normalized
