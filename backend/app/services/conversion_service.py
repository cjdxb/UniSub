"""Conversion CRUD, refresh, and token-pull logic."""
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
from app.services.crypto_service import decrypt_url
from app.services.safe_fetcher import fetch_url, FetchError
from app.services.token_service import generate_token, hash_token, display_token
from app.parsers.detector import detect_and_parse, DetectionError
from app.services.node_pipeline import run_pipeline, resolve_name_conflicts
from app.services.yaml_generator import generate_yaml
from app.services.setup_service import get_config_value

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
                      token_days: int = None) -> Conversion:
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
    return conv


def delete_conversion(conv: Conversion):
    conv.status = "deleted"
    db_session.commit()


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

def refresh_conversion(conv: Conversion, action: str = "refresh") -> Conversion:
    """
    Fetch all source subscriptions, parse nodes, run pipeline, generate YAML.
    Updates conversion record and writes a ConversionLog entry.
    """
    conv.last_refresh_at = _utcnow()
    user_settings = _get_user_settings(conv.user_id)
    max_nodes = int(get_config_value("max_node_count", 500))

    all_nodes = []
    sources = sorted(conv.conversion_sources, key=lambda cs: cs.sort_order)

    for cs in sources:
        src: SourceSubscription = cs.source_subscription
        if not src or not src.enabled:
            continue
        try:
            url = decrypt_url(src.source_url_encrypted)
            raw_data = fetch_url(url, user_agent=src.user_agent)
            nodes = detect_and_parse(raw_data)
        except FetchError as exc:
            logger.warning("Fetch failed for src=%s: %s", src.id, exc)
            src.last_error_code = exc.code
            src.last_error_message = str(exc)
            continue
        except DetectionError as exc:
            logger.warning("Parse failed for src=%s: %s", src.id, exc)
            src.last_error_code = exc.code
            src.last_error_message = str(exc)
            continue
        except Exception as exc:
            logger.exception("Unexpected error for src=%s", src.id)
            src.last_error_code = ErrorCode.SERVER_ERROR
            src.last_error_message = str(exc)
            continue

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

    # Final dedup across all sources
    all_nodes = resolve_name_conflicts(all_nodes)

    # Enforce node count limit
    if len(all_nodes) > max_nodes:
        logger.warning("Node count %d exceeds limit %d; truncating", len(all_nodes), max_nodes)
        all_nodes = all_nodes[:max_nodes]

    # Get rule content
    rule_content = None
    if conv.rule_id:
        rule = db_session.get(SubscriptionRule, conv.rule_id)
        if rule and rule.enabled:
            rule_content = rule.content
    if not rule_content:
        # Fall back to system default rule
        from app.services.setup_service import DEFAULT_SYSTEM_RULE_CONTENT
        rule_content = DEFAULT_SYSTEM_RULE_CONTENT

    # Generate YAML
    try:
        yaml_str = generate_yaml(all_nodes, rule_content)
    except Exception as exc:
        logger.exception("YAML generation failed for conv=%s", conv.id)
        _write_error(conv, user_settings, action, ErrorCode.YAML_GENERATE_FAILED, str(exc))
        db_session.commit()
        raise ConversionError(ErrorCode.YAML_GENERATE_FAILED, str(exc)) from exc

    # Persist result
    conv.last_yaml = yaml_str
    conv.node_count = len(all_nodes)
    conv.last_node_names = json.dumps([n["name"] for n in all_nodes], ensure_ascii=False)
    conv.last_success_at = _utcnow()
    conv.last_error_code = None
    conv.last_error_message = None

    _write_log(conv, action=action, success=True, node_count=len(all_nodes))
    db_session.commit()
    return conv


def get_yaml_for_token(token: str) -> str:
    """
    Return the YAML for a conversion identified by token.
    Uses cache when fresh; refreshes when stale.
    Falls back to last_yaml if refresh fails and fallback is enabled.
    """
    token_hash = hash_token(token)
    conv: Conversion = db_session.query(Conversion).filter(
        Conversion.token_hash == token_hash,
        Conversion.status == "active",
    ).first()

    if conv is None:
        raise ConversionError(ErrorCode.TOKEN_INVALID, "Invalid token")

    now = _utcnow()

    # Check expiry
    if conv.token_expires_at and now > conv.token_expires_at:
        raise ConversionError(ErrorCode.TOKEN_EXPIRED, "Token has expired")

    # Check cache
    cache_ttl = int(get_config_value("cache_ttl_minutes", 60))
    if conv.last_success_at and conv.last_yaml:
        age_minutes = (now - conv.last_success_at).total_seconds() / 60
        if age_minutes < cache_ttl:
            logger.debug("Serving cached YAML for conv=%s (age=%.1fm)", conv.id, age_minutes)
            _write_log(conv, action="token_pull", success=True, node_count=conv.node_count)
            db_session.commit()
            return conv.last_yaml

    # Cache stale — refresh
    try:
        refresh_conversion(conv, action="token_pull")
        return conv.last_yaml
    except ConversionError as exc:
        fallback = get_config_value("fallback_to_last_success", True)
        if fallback and conv.last_yaml:
            logger.warning(
                "Refresh failed for conv=%s; serving stale YAML. error=%s", conv.id, exc
            )
            return conv.last_yaml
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
