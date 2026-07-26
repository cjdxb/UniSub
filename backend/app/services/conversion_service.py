"""Conversion CRUD, refresh, and token-pull logic."""
import hashlib
import json
import logging
from datetime import datetime, timezone, timedelta

from app.extensions import db_session
from app.errors import ErrorCode
from app.models.conversion import Conversion
from app.models.conversion_source import ConversionSource
from app.models.conversion_log import ConversionLog
from app.models.source_subscription import SourceSubscription
from app.models.subscription_rule import SubscriptionRule
from app.services.safe_fetcher import FetchError
from app.services.token_service import generate_token, hash_token, display_token
from app.parsers.detector import DetectionError
from app.services.node_pipeline import run_pipeline, resolve_name_conflicts
from app.services.rule_service import RuleValidationError, validate_rule_content
from app.services.template_service import TemplateValidationError, get_template
from app.services.yaml_generator import compatible_nodes, generate_config
from app.services.output_formats import DEFAULT_OUTPUT_FORMAT, validate_output_format
from app.services.setup_service import get_config_value
from app.services.source_subscription_service import get_or_fetch_source_nodes
from app.services.subscription_cache import (
    get_cached_output_subscription,
    invalidate_cached_output_subscription,
    set_cached_output_subscription,
)

logger = logging.getLogger(__name__)


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ConversionError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


# ── Creation ──────────────────────────────────────────────────────────────────

def create_conversion(user_id: str, name: str, source_ids: list,
                      rule_id: str = None, auto_rename: bool = False,
                      token_days: int = None,
                      output_format: str = DEFAULT_OUTPUT_FORMAT) -> Conversion:
    """
    Create a new conversion record with a freshly generated token.
    Does NOT perform the initial fetch/build (caller must call refresh).
    """
    # Validate sources belong to user
    _validate_sources(user_id, source_ids)

    token = generate_token()
    expires_at = None
    if token_days:
        expires_at = _utcnow() + timedelta(days=token_days)

    conv = Conversion(
        user_id=user_id,
        name=name,
        rule_id=rule_id,
        auto_rename_nodes=auto_rename,
        output_format=validate_output_format(output_format),
        token_hash=hash_token(token),
        token_plain=token,
        token_display=display_token(token),
        token_expires_at=expires_at,
        status="active",
    )
    db_session.add(conv)
    db_session.flush()  # get conv.id

    for idx, src_id in enumerate(source_ids):
        cs = ConversionSource(
            conversion_id=conv.id,
            source_subscription_id=src_id,
            sort_order=idx,
        )
        db_session.add(cs)

    db_session.commit()
    return conv


def update_conversion(conv: Conversion, user_id: str, data: dict) -> Conversion:
    """Update mutable fields of a conversion."""
    if "name" in data:
        conv.name = data["name"]
    if "ruleId" in data:
        conv.rule_id = data["ruleId"]
    if "autoRenameNodes" in data:
        conv.auto_rename_nodes = data["autoRenameNodes"]
    if "outputFormat" in data:
        output_format = validate_output_format(data["outputFormat"])
        if output_format != conv.output_format:
            conv.output_format = output_format
            # Never serve a cached config generated for the previous platform.
            conv.last_yaml = None
            conv.last_success_at = None

    if "sourceIds" in data:
        source_ids = data["sourceIds"]
        _validate_sources(user_id, source_ids)
        # Remove old sources
        for cs in list(conv.conversion_sources):
            db_session.delete(cs)
        db_session.flush()
        for idx, src_id in enumerate(source_ids):
            cs = ConversionSource(
                conversion_id=conv.id,
                source_subscription_id=src_id,
                sort_order=idx,
            )
            db_session.add(cs)

    db_session.commit()
    invalidate_cached_output_subscription(conv.id)
    return conv


def delete_conversion(conv: Conversion):
    conv.status = "deleted"
    db_session.commit()
    invalidate_cached_output_subscription(conv.id)


def rotate_token(conv: Conversion, token_days: int = None) -> str:
    """Generate a new token for a conversion."""
    token = generate_token()
    conv.token_hash = hash_token(token)
    conv.token_plain = token
    conv.token_display = display_token(token)
    conv.token_rotated_at = _utcnow()
    if token_days is not None:
        conv.token_expires_at = _utcnow() + timedelta(days=token_days) if token_days else None
    db_session.commit()
    return token


def update_token_expiration(conv: Conversion, token_days: int = None):
    """Update the token expiration for a conversion."""
    if token_days is None:
        conv.token_expires_at = None
    else:
        conv.token_expires_at = _utcnow() + timedelta(days=token_days)
    db_session.commit()


# ── Refresh / build ───────────────────────────────────────────────────────────

def refresh_conversion(
    conv: Conversion,
    action: str = "refresh",
    generation_definitions: tuple[str, str, str] | None = None,
) -> Conversion:
    """
    Resolve source nodes from their independent caches, then generate config.
    Updates conversion record and writes a ConversionLog entry.
    """
    conv.last_refresh_at = _utcnow()
    user_settings = _get_user_settings(conv.user_id)
    max_nodes = int(get_config_value("max_node_count", 500))

    all_nodes = []
    successful_sources = 0
    source_errors = []
    sources = sorted(conv.conversion_sources, key=lambda cs: cs.sort_order)

    for cs in sources:
        src: SourceSubscription = cs.source_subscription
        if not src or not src.enabled:
            continue
        try:
            nodes, cache_hit = get_or_fetch_source_nodes(src)
        except FetchError as exc:
            logger.warning("Fetch failed for src=%s: %s", src.id, exc)
            src.last_error_code = exc.code
            src.last_error_message = str(exc)
            source_errors.append((exc.code, str(exc)))
            continue
        except DetectionError as exc:
            logger.warning("Parse failed for src=%s: %s", src.id, exc)
            src.last_error_code = exc.code
            src.last_error_message = str(exc)
            source_errors.append((exc.code, str(exc)))
            continue
        except Exception as exc:
            logger.exception("Unexpected error for src=%s", src.id)
            src.last_error_code = ErrorCode.SERVER_ERROR
            src.last_error_message = str(exc)
            source_errors.append((ErrorCode.SERVER_ERROR, str(exc)))
            continue

        if not nodes:
            message = "Source subscription contains no supported proxy nodes"
            logger.warning("Empty subscription for src=%s", src.id)
            src.last_error_code = ErrorCode.EMPTY_SUBSCRIPTION
            src.last_error_message = message
            source_errors.append((ErrorCode.EMPTY_SUBSCRIPTION, message))
            continue

        successful_sources += 1
        if not cache_hit:
            src.last_fetch_at = _utcnow()
            src.last_error_code = None
            src.last_error_message = None

        # Per-source pipeline (auto-rename uses source name)
        processed = run_pipeline(
            nodes,
            user_settings,
            auto_rename=conv.auto_rename_nodes,
            source_name=src.name,
        )
        all_nodes.extend(processed)

    if successful_sources == 0:
        if source_errors:
            error_code, error_message = source_errors[0]
        elif not sources:
            error_code = ErrorCode.NO_SOURCE_SUBSCRIPTION_SELECTED
            error_message = "No source subscriptions selected"
        else:
            error_code = ErrorCode.EMPTY_SUBSCRIPTION
            error_message = "No enabled source subscriptions produced proxy nodes"
        _write_error(conv, user_settings, action, error_code, error_message)
        db_session.commit()
        raise ConversionError(error_code, error_message)

    # Final dedup across all sources
    all_nodes = resolve_name_conflicts(all_nodes)

    if not all_nodes:
        error_message = "All proxy nodes were removed by the node filters"
        _write_error(
            conv, user_settings, action,
            ErrorCode.EMPTY_SUBSCRIPTION, error_message,
        )
        db_session.commit()
        raise ConversionError(ErrorCode.EMPTY_SUBSCRIPTION, error_message)

    # Enforce node count limit
    if len(all_nodes) > max_nodes:
        logger.warning("Node count %d exceeds limit %d; truncating", len(all_nodes), max_nodes)
        all_nodes = all_nodes[:max_nodes]

    try:
        if generation_definitions is None:
            rule_content, template_content, definition_hash = (
                _resolve_generation_definitions(conv)
            )
        else:
            rule_content, template_content, definition_hash = generation_definitions
    except ConversionError as exc:
        _write_error(
            conv,
            user_settings,
            action,
            exc.code,
            str(exc),
        )
        db_session.commit()
        raise

    output_format = conv.output_format or DEFAULT_OUTPUT_FORMAT
    output_nodes = compatible_nodes(all_nodes, output_format)
    if not output_nodes:
        error_message = (
            f"No proxy nodes are compatible with output format: {output_format}"
        )
        _write_error(
            conv, user_settings, action,
            ErrorCode.UNSUPPORTED_PROTOCOL, error_message,
        )
        db_session.commit()
        raise ConversionError(ErrorCode.UNSUPPORTED_PROTOCOL, error_message)

    # Generate the platform-specific output config.
    try:
        config_str = generate_config(
            output_nodes,
            rule_content,
            output_format=output_format,
            template_override=template_content,
        )
    except Exception as exc:
        logger.exception("YAML generation failed for conv=%s", conv.id)
        _write_error(conv, user_settings, action, ErrorCode.YAML_GENERATE_FAILED, str(exc))
        db_session.commit()
        raise ConversionError(ErrorCode.YAML_GENERATE_FAILED, str(exc)) from exc

    # Persist result
    conv.last_yaml = config_str
    conv.last_definition_hash = definition_hash
    conv.node_count = len(output_nodes)
    conv.last_node_names = json.dumps(
        [n["name"] for n in output_nodes], ensure_ascii=False
    )
    conv.last_success_at = _utcnow()
    conv.last_error_code = None
    conv.last_error_message = None

    _write_log(conv, action=action, success=True, node_count=len(output_nodes))
    db_session.commit()
    return conv


def get_or_generate_config(
    conv: Conversion,
    action: str = "refresh",
    force: bool = False,
) -> tuple[str, str, str]:
    """Return Redis-cached config or generate and cache a new one."""
    generation_definitions = _resolve_generation_definitions(conv)
    definition_hash = generation_definitions[2]
    cache_ttl_seconds = int(
        get_config_value("output_cache_ttl_seconds", 86400)
    )
    if not force and cache_ttl_seconds > 0:
        cached = get_cached_output_subscription(conv.id, definition_hash)
        if cached is not None:
            logger.debug("Serving Redis-cached config for conv=%s", conv.id)
            _write_log(
                conv,
                action=action,
                success=True,
                node_count=conv.node_count,
            )
            db_session.commit()
            return (
                cached,
                conv.output_format or DEFAULT_OUTPUT_FORMAT,
                conv.name,
            )

    refresh_conversion(
        conv,
        action=action,
        generation_definitions=generation_definitions,
    )
    if cache_ttl_seconds > 0:
        set_cached_output_subscription(
            conv.id,
            conv.last_yaml,
            cache_ttl_seconds,
            definition_hash,
        )
    return conv.last_yaml, conv.output_format or DEFAULT_OUTPUT_FORMAT, conv.name


def _resolve_rule_content(conv: Conversion) -> str:
    """Resolve and validate the database rule used by one conversion."""
    if conv.rule_id:
        rule = db_session.get(SubscriptionRule, conv.rule_id)
    else:
        rule = (
            db_session.query(SubscriptionRule)
            .filter_by(
                is_system=True,
                is_default=True,
                enabled=True,
            )
            .first()
        )
    if rule is None or not rule.enabled:
        raise ConversionError(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            "No enabled subscription rule is configured in the database",
        )
    try:
        validate_rule_content(rule.content)
    except RuleValidationError as exc:
        raise ConversionError(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            f"Stored subscription rule is invalid: {exc}",
        ) from exc
    return rule.content


def _resolve_generation_definitions(
    conv: Conversion,
) -> tuple[str, str, str]:
    """Load valid DB rule/template and derive their cache dependency hash."""
    output_format = conv.output_format or DEFAULT_OUTPUT_FORMAT
    rule_content = _resolve_rule_content(conv)
    try:
        template_content = get_template(output_format)
    except TemplateValidationError as exc:
        raise ConversionError(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            f"Stored output template is invalid: {exc}",
        ) from exc
    digest = hashlib.sha256()
    for value in (output_format, rule_content, template_content):
        digest.update(value.encode("utf-8"))
        digest.update(b"\0")
    return rule_content, template_content, digest.hexdigest()


def get_config_for_token(token: str) -> tuple[str, str, str]:
    """Return cached or newly generated config for a subscription token."""
    token_hash = hash_token(token)
    conv: Conversion = db_session.query(Conversion).filter(
        Conversion.token_hash == token_hash,
        Conversion.status == "active",
    ).first()

    if conv is None:
        raise ConversionError(ErrorCode.TOKEN_INVALID, "Invalid token")

    # Check expiry
    now = _utcnow()
    if conv.token_expires_at and now > conv.token_expires_at:
        raise ConversionError(ErrorCode.TOKEN_EXPIRED, "Token has expired")

    try:
        return get_or_generate_config(conv, action="token_pull")
    except ConversionError as exc:
        if exc.code in {
            ErrorCode.CONFIG_VALIDATION_FAILED,
            ErrorCode.YAML_GENERATE_FAILED,
        }:
            raise
        fallback = get_config_value("fallback_to_last_success", True)
        current_definition_hash = _resolve_generation_definitions(conv)[2]
        if (
            fallback
            and conv.last_yaml
            and conv.last_definition_hash == current_definition_hash
        ):
            logger.warning(
                "Refresh failed for conv=%s; serving stale YAML. error=%s", conv.id, exc
            )
            return (
                conv.last_yaml,
                conv.output_format or DEFAULT_OUTPUT_FORMAT,
                conv.name,
            )
        raise


# ── Helpers ───────────────────────────────────────────────────────────────────

def _validate_sources(user_id: str, source_ids: list):
    if not source_ids:
        raise ConversionError(
            ErrorCode.NO_SOURCE_SUBSCRIPTION_SELECTED, "No source subscriptions selected"
        )
    for src_id in source_ids:
        src = db_session.get(SourceSubscription, src_id)
        if src is None or src.user_id != user_id:
            raise ConversionError(
                ErrorCode.SOURCE_SUBSCRIPTION_NOT_FOUND,
                f"Source subscription not found: {src_id}",
            )


def _get_user_settings(user_id: str) -> dict:
    from app.models.user_settings import UserSettings
    settings = db_session.query(UserSettings).filter_by(user_id=user_id).first()
    if settings:
        return settings.to_dict()
    # Return defaults
    return {
        "filterKeywords": [],
        "keepKeywords": [],
        "renameRules": [],
        "removeEmoji": True,
        "removeMultiplier": True,
        "removeInfoNodes": True,
    }


def _write_log(conv: Conversion, action: str, success: bool,
               node_count: int = None, error_code: str = None, error_message: str = None):
    log = ConversionLog(
        conversion_id=conv.id,
        user_id=conv.user_id,
        action=action,
        success=success,
        error_code=error_code,
        error_message=error_message,
        node_count=node_count,
    )
    db_session.add(log)


def _write_error(conv: Conversion, user_settings: dict, action: str,
                 error_code: str, error_message: str):
    conv.last_error_code = error_code
    conv.last_error_message = error_message
    _write_log(conv, action=action, success=False,
               error_code=error_code, error_message=error_message)
