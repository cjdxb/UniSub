"""User settings endpoints."""
from flask import Blueprint, request
from pydantic import ValidationError

from app.errors import success_response, error_response, ErrorCode
from app.extensions import db_session
from app.models.user_settings import UserSettings
from app.schemas.user_settings import UpdateUserSettingsSchema
from app.services.auth_service import login_required, get_current_user

bp = Blueprint("user_settings", __name__)


def _get_or_create_settings(user_id: str) -> UserSettings:
    settings = db_session.query(UserSettings).filter_by(user_id=user_id).first()
    if settings is None:
        settings = UserSettings(user_id=user_id)
        db_session.add(settings)
        db_session.commit()
    return settings


@bp.get("/api/user/settings")
@login_required
def get_settings():
    user = get_current_user()
    settings = _get_or_create_settings(user.id)
    return success_response(settings.to_dict())


@bp.put("/api/user/settings")
@login_required
def update_settings():
    user = get_current_user()
    raw = request.get_json(silent=True) or {}
    try:
        payload = UpdateUserSettingsSchema(**raw)
    except ValidationError as exc:
        return error_response(ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
                              details={"fields": exc.errors()}, status_code=422)

    settings = _get_or_create_settings(user.id)
    data = payload.model_dump(exclude_none=True)

    # Validate default_rule_id if provided
    if "defaultRuleId" in data:
        from app.models.subscription_rule import SubscriptionRule
        from sqlalchemy import or_
        rule = db_session.query(SubscriptionRule).filter(
            SubscriptionRule.id == data["defaultRuleId"],
            or_(
                SubscriptionRule.is_system == True,  # noqa: E712
                SubscriptionRule.user_id == user.id,
            )
        ).first()
        if rule is None:
            return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
        settings.default_rule_id = data["defaultRuleId"]

    if "locale" in data:
        settings.locale = data["locale"]
    if "defaultAutoRenameNodes" in data:
        settings.default_auto_rename_nodes = data["defaultAutoRenameNodes"]
    if "filterKeywords" in data:
        settings.filter_keywords = data["filterKeywords"]
    if "keepKeywords" in data:
        settings.keep_keywords = data["keepKeywords"]
    if "renameRules" in data:
        settings.rename_rules = data["renameRules"]
    if "removeEmoji" in data:
        settings.remove_emoji = data["removeEmoji"]
    if "removeMultiplier" in data:
        settings.remove_multiplier = data["removeMultiplier"]
    if "removeInfoNodes" in data:
        settings.remove_info_nodes = data["removeInfoNodes"]

    db_session.commit()
    return success_response({})
