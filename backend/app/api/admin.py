"""Admin-only endpoints."""
import json
from flask import Blueprint, request
from pydantic import ValidationError

from app.errors import success_response, error_response, list_response, paginate_query, ErrorCode
from app.extensions import db_session
from app.models.conversion import Conversion
from app.models.subscription_rule import SubscriptionRule
from app.models.system_config import SystemConfig
from app.schemas.admin import UpdateSystemSettingsSchema
from app.services.auth_service import admin_required, get_current_user
from app.services.conversion_service import rotate_token, delete_conversion, ConversionError
from app.services.rule_service import validate_rule_content, RuleValidationError
from app.services.setup_service import get_config_value, set_config_value, get_all_configs
from app.services.yaml_generator import generate_yaml
from app.services.template_service import validate_template, TemplateValidationError

bp = Blueprint("admin", __name__)


# ── System default rules ──────────────────────────────────────────────────────

@bp.get("/api/admin/system-rules")
@admin_required
def get_system_rules():
    rule = (
        db_session.query(SubscriptionRule)
        .filter_by(is_system=True, enabled=True)
        .first()
    )
    if rule is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    return success_response({
        "id": rule.id,
        "content": rule.content,
        "updatedAt": rule.updated_at.isoformat() if rule.updated_at else None,
    })


@bp.put("/api/admin/system-rules")
@admin_required
def update_system_rules():
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", "")
    try:
        validate_rule_content(content)
    except RuleValidationError as exc:
        return error_response(exc.code, "errors.configValidationFailed",
                              details=exc.details, status_code=400)

    rule = (
        db_session.query(SubscriptionRule)
        .filter_by(is_system=True, enabled=True)
        .first()
    )
    if rule is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    rule.content = content
    db_session.commit()
    return success_response({})


@bp.post("/api/admin/system-rules/validate")
@admin_required
def validate_system_rules():
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", "")
    errors = []
    try:
        validate_rule_content(content)
    except RuleValidationError as exc:
        errors.append({
            "messageKey": "errors.configValidationFailed",
            "messageParams": {"detail": str(exc)},
        })
    return success_response({"valid": len(errors) == 0, "errors": errors})


@bp.post("/api/admin/system-rules/preview")
@admin_required
def preview_system_rules():
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", "")
    try:
        validate_rule_content(content)
        yaml_str = generate_yaml([], content)
        return success_response({"yaml": yaml_str})
    except RuleValidationError as exc:
        return error_response(exc.code, "errors.configValidationFailed",
                              details=exc.details, status_code=400)
    except Exception as exc:
        return error_response(ErrorCode.YAML_GENERATE_FAILED, "errors.yamlGenerateFailed",
                              details={"detail": str(exc)}, status_code=500)


# ── System template ───────────────────────────────────────────────────────────

@bp.get("/api/admin/template")
@admin_required
def get_template():
    cfg = db_session.get(SystemConfig, "system_output_template")
    content = cfg.value if cfg else ""
    updated_at = cfg.updated_at.isoformat() if cfg and cfg.updated_at else None
    return success_response({"content": content, "updatedAt": updated_at})


@bp.put("/api/admin/template")
@admin_required
def update_template():
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", "")
    try:
        validate_template(content)
    except TemplateValidationError as exc:
        return error_response(ErrorCode.CONFIG_VALIDATION_FAILED, "errors.configValidationFailed",
                              details={"detail": str(exc)}, status_code=400)
    set_config_value("system_output_template", content)
    return success_response({})


@bp.post("/api/admin/template/validate")
@admin_required
def validate_template_view():
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", "")
    errors = []
    try:
        validate_template(content)
    except TemplateValidationError as exc:
        errors.append({
            "messageKey": "errors.configValidationFailed",
            "messageParams": {"detail": str(exc)},
        })
    return success_response({"valid": len(errors) == 0, "errors": errors})


@bp.post("/api/admin/template/preview")
@admin_required
def preview_template():
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", "")
    try:
        validate_template(content)
        from app.services.setup_service import DEFAULT_SYSTEM_RULE_CONTENT
        yaml_str = generate_yaml([], DEFAULT_SYSTEM_RULE_CONTENT, template_override=content)
        return success_response({"yaml": yaml_str})
    except TemplateValidationError as exc:
        return error_response(ErrorCode.CONFIG_VALIDATION_FAILED, "errors.configValidationFailed",
                              details={"detail": str(exc)}, status_code=400)
    except Exception as exc:
        return error_response(ErrorCode.YAML_GENERATE_FAILED, "errors.yamlGenerateFailed",
                              details={"detail": str(exc)}, status_code=500)


# ── System settings ───────────────────────────────────────────────────────────

SETTINGS_KEYS = [
    "site_name", "site_subtitle",
    "cache_ttl_minutes", "request_timeout_seconds", "max_subscription_size_mb",
    "max_node_count", "fallback_to_last_success", "allow_yaml_preview",
    "allow_yaml_download", "default_token_days", "max_token_days",
    "default_locale", "supported_locales",
]

DEFAULT_SETTINGS_VALUES = {
    "site_name": "UniSub",
    "site_subtitle": "订阅转换工具",
    "cache_ttl_minutes": 60,
    "request_timeout_seconds": 15,
    "max_subscription_size_mb": 5,
    "max_node_count": 500,
    "fallback_to_last_success": True,
    "allow_yaml_preview": True,
    "allow_yaml_download": True,
    "default_token_days": 90,
    "max_token_days": 365,
    "default_locale": "zh-CN",
    "supported_locales": ["zh-CN"],
}


def _camel(snake: str) -> str:
    parts = snake.split("_")
    return parts[0] + "".join(p.title() for p in parts[1:])


@bp.get("/api/admin/settings")
@admin_required
def get_system_settings():
    all_cfg = get_all_configs()
    result = {}
    for key in SETTINGS_KEYS:
        val = all_cfg.get(key, DEFAULT_SETTINGS_VALUES.get(key))
        result[_camel(key)] = val
    return success_response(result)


@bp.put("/api/admin/settings")
@admin_required
def update_system_settings():
    raw = request.get_json(silent=True) or {}
    try:
        payload = UpdateSystemSettingsSchema(**raw)
    except ValidationError as exc:
        return error_response(ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
                              details={"fields": exc.errors()}, status_code=422)

    data = payload.model_dump(exclude_none=True)
    # Convert camelCase keys back to snake_case
    key_map = {_camel(k): k for k in SETTINGS_KEYS}
    for camel_key, value in data.items():
        snake_key = key_map.get(camel_key, camel_key)
        if snake_key in SETTINGS_KEYS:
            set_config_value(snake_key, value)

    return success_response({})


# ── Admin conversions ─────────────────────────────────────────────────────────

@bp.get("/api/admin/conversions")
@admin_required
def list_all_conversions():
    page = int(request.args.get("page", 1))
    page_size = min(int(request.args.get("pageSize", 20)), 100)

    query = (
        db_session.query(Conversion)
        .filter(Conversion.status != "deleted")
        .order_by(Conversion.created_at.desc())
    )
    items, total = paginate_query(query, page, page_size)

    def serialize(conv: Conversion):
        return {
            "id": conv.id,
            "name": conv.name,
            "user": {"id": conv.user_id, "username": conv.user.username if conv.user else None},
            "nodeCount": conv.node_count,
            "tokenDisplay": conv.token_display,
            "lastSuccessAt": conv.last_success_at.isoformat() if conv.last_success_at else None,
            "lastErrorCode": conv.last_error_code,
            "lastErrorKey": conv.last_error_key,
            "status": conv.status,
        }

    return list_response(items, page, page_size, total, serializer=serialize)


@bp.get("/api/admin/conversions/<string:conv_id>/subscription-link")
@admin_required
def admin_get_subscription_link(conv_id):
    conv = db_session.get(Conversion, conv_id)
    if conv is None or conv.status == "deleted":
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    host = request.host
    full_url = f"https://{host}/sub/{conv.token_plain}"
    masked_url = f"https://{host}/sub/****{conv.token_plain[-4:]}"
    return success_response({"subscriptionUrl": full_url, "subscriptionUrlMasked": masked_url})


@bp.post("/api/admin/conversions/<string:conv_id>/rotate-token")
@admin_required
def admin_rotate_token(conv_id):
    conv = db_session.get(Conversion, conv_id)
    if conv is None or conv.status == "deleted":
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    raw = request.get_json(silent=True) or {}
    token_days = raw.get("tokenDays")
    rotate_token(conv, token_days=token_days)
    host = request.host
    return success_response({
        "subscriptionUrl": f"https://{host}/sub/{conv.token_plain}",
        "subscriptionUrlMasked": f"https://{host}/sub/****{conv.token_plain[-4:]}",
        "tokenExpiresAt": conv.token_expires_at.isoformat() if conv.token_expires_at else None,
        "tokenRotatedAt": conv.token_rotated_at.isoformat() if conv.token_rotated_at else None,
    })


@bp.delete("/api/admin/conversions/<string:conv_id>")
@admin_required
def admin_delete_conversion(conv_id):
    conv = db_session.get(Conversion, conv_id)
    if conv is None or conv.status == "deleted":
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    delete_conversion(conv)
    return success_response({})
