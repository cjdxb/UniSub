"""Subscription rule CRUD endpoints."""
from flask import Blueprint, request
from pydantic import ValidationError

from app.errors import success_response, error_response, list_response, paginate_query, ErrorCode
from app.extensions import db_session
from app.models.subscription_rule import SubscriptionRule
from app.schemas.rule import CreateRuleSchema, UpdateRuleSchema
from app.services.auth_service import login_required, get_current_user
from app.services.rule_service import (
    create_rule, update_rule, delete_rule, validate_rule_content, RuleValidationError,
)
from app.services.yaml_generator import generate_config

bp = Blueprint("rules", __name__)


def _get_or_404(rule_id: str, user_id: str):
    rule = db_session.get(SubscriptionRule, rule_id)
    if rule is None:
        return None
    # User can access own rules or system rules
    if not rule.is_system and rule.user_id != user_id:
        return None
    return rule


def _get_own_or_404(rule_id: str, user_id: str):
    """Get a non-system rule owned by this user."""
    rule = db_session.get(SubscriptionRule, rule_id)
    if rule is None or rule.is_system or rule.user_id != user_id:
        return None
    return rule


@bp.get("/api/rules")
@login_required
def list_rules():
    user = get_current_user()
    page = int(request.args.get("page", 1))
    page_size = min(int(request.args.get("pageSize", 20)), 100)

    from sqlalchemy import or_
    query = (
        db_session.query(SubscriptionRule)
        .filter(or_(
            SubscriptionRule.is_system == True,  # noqa: E712
            SubscriptionRule.user_id == user.id,
        ))
        .filter(SubscriptionRule.enabled == True)  # noqa: E712
        .order_by(SubscriptionRule.is_system.desc(), SubscriptionRule.created_at.desc())
    )
    items, total = paginate_query(query, page, page_size)
    return list_response(items, page, page_size, total, serializer=lambda x: x.to_dict())


@bp.post("/api/rules")
@login_required
def create_rule_view():
    user = get_current_user()
    raw = request.get_json(silent=True) or {}
    try:
        payload = CreateRuleSchema(**raw)
    except ValidationError as exc:
        return error_response(ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
                              details={"fields": exc.errors()}, status_code=422)
    try:
        rule = create_rule(user.id, payload.name, payload.content)
    except RuleValidationError as exc:
        return error_response(exc.code, "errors.configValidationFailed",
                              details=exc.details, status_code=400)
    return success_response(rule.to_dict(), status_code=201)


@bp.get("/api/rules/default")
@login_required
def get_default_rule():
    rule = (
        db_session.query(SubscriptionRule)
        .filter_by(
            is_system=True,
            is_default=True,
            enabled=True,
        )
        .first()
    )
    if rule is None:
        return error_response(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            "errors.configValidationFailed",
            details={"detail": "System default rule is not configured in the database"},
            status_code=500,
        )
    try:
        validate_rule_content(rule.content)
    except RuleValidationError as exc:
        return error_response(
            exc.code,
            "errors.configValidationFailed",
            details={"detail": str(exc)},
            status_code=500,
        )
    return success_response(rule.to_dict())


@bp.get("/api/rules/<string:rule_id>")
@login_required
def get_rule(rule_id):
    user = get_current_user()
    rule = _get_or_404(rule_id, user.id)
    if rule is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    return success_response(rule.to_dict())


@bp.put("/api/rules/<string:rule_id>")
@login_required
def update_rule_view(rule_id):
    user = get_current_user()
    rule = _get_own_or_404(rule_id, user.id)
    if rule is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)

    raw = request.get_json(silent=True) or {}
    try:
        payload = UpdateRuleSchema(**raw)
    except ValidationError as exc:
        return error_response(ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
                              details={"fields": exc.errors()}, status_code=422)
    try:
        rule = update_rule(rule, payload.model_dump(exclude_none=True))
    except RuleValidationError as exc:
        return error_response(exc.code, "errors.configValidationFailed",
                              details=exc.details, status_code=400)
    return success_response(rule.to_dict())


@bp.delete("/api/rules/<string:rule_id>")
@login_required
def delete_rule_view(rule_id):
    user = get_current_user()
    rule = _get_own_or_404(rule_id, user.id)
    if rule is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    try:
        delete_rule(rule)
    except RuleValidationError as exc:
        from app.models.conversion import Conversion
        usages = (
            db_session.query(Conversion)
            .filter(Conversion.rule_id == rule_id, Conversion.status != "deleted")
            .all()
        )
        return error_response(
            exc.code, "errors.ruleInUse",
            message_params={"count": len(usages)},
            details={
                "usageCount": len(usages),
                "conversions": [{"id": c.id, "name": c.name} for c in usages],
            },
            status_code=409,
        )
    return success_response({})


def _validate_content(content: str):
    errors = []
    try:
        validate_rule_content(content)
    except RuleValidationError as exc:
        errors.append({
            "messageKey": "errors.configValidationFailed",
            "messageParams": {"detail": str(exc)},
        })
    return errors


@bp.post("/api/rules/validate")
@login_required
def validate_new_rule():
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", "")
    errors = _validate_content(content)
    return success_response({"valid": len(errors) == 0, "errors": errors})


@bp.post("/api/rules/<string:rule_id>/validate")
@login_required
def validate_existing_rule(rule_id):
    user = get_current_user()
    rule = _get_or_404(rule_id, user.id)
    if rule is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", "")
    errors = _validate_content(content)
    return success_response({"valid": len(errors) == 0, "errors": errors})


@bp.post("/api/rules/preview")
@login_required
def preview_new_rule():
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", "")
    try:
        validate_rule_content(content)
        yaml_str = generate_config([], content)
        return success_response({"yaml": yaml_str})
    except RuleValidationError as exc:
        return error_response(exc.code, "errors.configValidationFailed",
                              details=exc.details, status_code=400)
    except Exception as exc:
        return error_response(ErrorCode.YAML_GENERATE_FAILED, "errors.yamlGenerateFailed",
                              details={"detail": str(exc)}, status_code=500)


@bp.post("/api/rules/<string:rule_id>/preview")
@login_required
def preview_existing_rule(rule_id):
    user = get_current_user()
    rule = _get_or_404(rule_id, user.id)
    if rule is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    raw = request.get_json(silent=True) or {}
    content = raw.get("content", rule.content)
    try:
        validate_rule_content(content)
        yaml_str = generate_config([], content)
        return success_response({"yaml": yaml_str})
    except RuleValidationError as exc:
        return error_response(exc.code, "errors.configValidationFailed",
                              details=exc.details, status_code=400)
    except Exception as exc:
        return error_response(ErrorCode.YAML_GENERATE_FAILED, "errors.yamlGenerateFailed",
                              details={"detail": str(exc)}, status_code=500)


@bp.post("/api/rules/copy-default")
@login_required
def copy_default_rule():
    user = get_current_user()
    raw = request.get_json(silent=True) or {}
    name = raw.get("name", "系统默认规则 - 副本")

    system_rule = (
        db_session.query(SubscriptionRule)
        .filter_by(is_system=True, is_default=True, enabled=True)
        .first()
    )
    if system_rule is None:
        return error_response(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            "errors.configValidationFailed",
            details={"detail": "System default rule is not configured in the database"},
            status_code=500,
        )
    try:
        validate_rule_content(system_rule.content)
    except RuleValidationError as exc:
        return error_response(
            exc.code,
            "errors.configValidationFailed",
            details={"detail": str(exc)},
            status_code=500,
        )

    new_rule = SubscriptionRule(
        user_id=user.id,
        name=name,
        content=system_rule.content,
        is_system=False,
        is_default=False,
        enabled=True,
    )
    db_session.add(new_rule)
    db_session.commit()
    return success_response(new_rule.to_dict(), status_code=201)
