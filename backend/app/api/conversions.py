"""Conversion (output subscription) endpoints."""
import json
from flask import Blueprint, request

from app.errors import success_response, error_response, list_response, paginate_query, ErrorCode
from app.extensions import db_session
from app.models.conversion import Conversion
from app.models.conversion_log import ConversionLog
from app.models.source_subscription import SourceSubscription
from app.schemas.conversion import CreateConversionSchema, UpdateConversionSchema, TokenExpirationSchema
from app.services.auth_service import login_required, get_current_user
from app.services.conversion_service import (
    create_conversion, update_conversion, delete_conversion,
    get_or_generate_config, rotate_token, update_token_expiration, ConversionError,
)
from app.services.setup_service import get_config_value, get_site_base_url
from app.services.output_formats import (
    attachment_content_disposition,
    output_format_meta,
)
from pydantic import ValidationError

bp = Blueprint("conversions", __name__)


def _get_or_404(conv_id: str, user_id: str):
    conv = db_session.get(Conversion, conv_id)
    if conv is None or conv.user_id != user_id or conv.status == "deleted":
        return None
    return conv


def _source_info(conv: Conversion):
    return [
        {"id": cs.source_subscription_id, "name": cs.source_subscription.name if cs.source_subscription else None}
        for cs in conv.conversion_sources
    ]


def _subscription_url_masked(conv: Conversion, base_url: str) -> str:
    return f"{base_url}/sub/****{conv.token_plain[-4:]}"


def _subscription_url_full(conv: Conversion, base_url: str) -> str:
    return f"{base_url}/sub/{conv.token_plain}"


def _conv_to_dict(conv: Conversion, base_url: str, include_sources=True):
    d = conv.to_dict()
    d["subscriptionUrlMasked"] = _subscription_url_masked(conv, base_url)
    if include_sources:
        d["sourceSubscriptions"] = _source_info(conv)
    rule_name = conv.rule.name if conv.rule else None
    d["ruleName"] = rule_name
    # include sample node names
    if conv.last_node_names:
        try:
            names = json.loads(conv.last_node_names)
            d["sampleNodeNames"] = names[:5]
        except Exception:
            d["sampleNodeNames"] = []
    else:
        d["sampleNodeNames"] = []
    return d


@bp.get("/api/conversions")
@login_required
def list_conversions():
    user = get_current_user()
    page = int(request.args.get("page", 1))
    page_size = min(int(request.args.get("pageSize", 20)), 100)

    query = (
        db_session.query(Conversion)
        .filter(Conversion.user_id == user.id, Conversion.status != "deleted")
        .order_by(Conversion.created_at.desc())
    )
    items, total = paginate_query(query, page, page_size)
    base_url = get_site_base_url(request.host_url)
    return list_response(
        items, page, page_size, total,
        serializer=lambda x: _conv_to_dict(x, base_url),
    )


@bp.post("/api/conversions")
@login_required
def create_conversion_view():
    user = get_current_user()
    raw = request.get_json(silent=True) or {}
    try:
        payload = CreateConversionSchema(**raw)
    except ValidationError as exc:
        return error_response(ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
                              details={"fields": exc.errors()}, status_code=422)

    # Determine token days
    token_days = payload.tokenDays
    if token_days is None:
        token_days = int(get_config_value("default_token_days", 90))

    try:
        conv = create_conversion(
            user_id=user.id,
            name=payload.name,
            source_ids=payload.sourceIds,
            rule_id=payload.ruleId,
            auto_rename=payload.autoRenameNodes,
            token_days=token_days,
            output_format=payload.outputFormat,
        )
        get_or_generate_config(conv, action="create", force=True)
    except ConversionError as exc:
        return error_response(exc.code, f"errors.{exc.code.lower()}", status_code=400)

    base_url = get_site_base_url(request.host_url)
    return success_response({
        "conversionId": conv.id,
        "subscriptionUrl": _subscription_url_full(conv, base_url),
        "subscriptionUrlMasked": _subscription_url_masked(conv, base_url),
        "nodeCount": conv.node_count,
        "sampleNodeNames": json.loads(conv.last_node_names)[:5] if conv.last_node_names else [],
        "tokenExpiresAt": conv.token_expires_at.isoformat() if conv.token_expires_at else None,
        "outputFormat": conv.output_format,
    }, status_code=201)


@bp.get("/api/conversions/<string:conv_id>")
@login_required
def get_conversion(conv_id):
    user = get_current_user()
    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    return success_response(_conv_to_dict(conv, get_site_base_url(request.host_url)))


@bp.put("/api/conversions/<string:conv_id>")
@login_required
def update_conversion_view(conv_id):
    user = get_current_user()
    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)

    raw = request.get_json(silent=True) or {}
    try:
        payload = UpdateConversionSchema(**raw)
    except ValidationError as exc:
        return error_response(ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
                              details={"fields": exc.errors()}, status_code=422)

    try:
        data = payload.model_dump(exclude_none=True)
        conv = update_conversion(conv, user.id, data)
        refresh_now = raw.get("refreshNow", False)
        refreshed = False
        if refresh_now:
            get_or_generate_config(conv, action="refresh", force=True)
            refreshed = True
    except ConversionError as exc:
        return error_response(exc.code, f"errors.{exc.code.lower()}", status_code=400)

    return success_response({"id": conv.id, "refreshed": refreshed})


@bp.delete("/api/conversions/<string:conv_id>")
@login_required
def delete_conversion_view(conv_id):
    user = get_current_user()
    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    delete_conversion(conv)
    return success_response({})


@bp.post("/api/conversions/<string:conv_id>/refresh")
@login_required
def manual_refresh(conv_id):
    user = get_current_user()
    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    try:
        get_or_generate_config(conv, action="manual_refresh", force=True)
    except ConversionError as exc:
        return error_response(exc.code, f"errors.{exc.code.lower()}", status_code=400)

    names = json.loads(conv.last_node_names)[:5] if conv.last_node_names else []
    return success_response({
        "nodeCount": conv.node_count,
        "sampleNodeNames": names,
        "lastSuccessAt": conv.last_success_at.isoformat() if conv.last_success_at else None,
    })


@bp.get("/api/conversions/<string:conv_id>/preview")
@login_required
def preview_yaml(conv_id):
    user = get_current_user()
    allow = get_config_value("allow_yaml_preview", True)
    if not allow:
        return error_response(ErrorCode.FORBIDDEN, "error.forbidden", status_code=403)

    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    try:
        content, output_format, _name = get_or_generate_config(
            conv,
            action="preview",
        )
    except ConversionError as exc:
        return error_response(exc.code, f"errors.{exc.code.lower()}", status_code=400)

    return success_response({
        "content": content,
        "outputFormat": output_format,
    })


@bp.get("/api/conversions/<string:conv_id>/download")
@login_required
def download_yaml(conv_id):
    from flask import Response
    user = get_current_user()
    allow = get_config_value("allow_yaml_download", True)
    if not allow:
        return error_response(ErrorCode.FORBIDDEN, "error.forbidden", status_code=403)

    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    try:
        content, output_format, _name = get_or_generate_config(
            conv,
            action="download",
        )
    except ConversionError as exc:
        return error_response(exc.code, f"errors.{exc.code.lower()}", status_code=400)

    meta = output_format_meta(output_format)
    return Response(
        content,
        mimetype=meta["mimetype"],
        headers={
            "Content-Disposition": attachment_content_disposition(
                conv.name,
                meta["extension"],
            )
        },
    )


@bp.get("/api/conversions/<string:conv_id>/subscription-link")
@login_required
def get_subscription_link(conv_id):
    user = get_current_user()
    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    base_url = get_site_base_url(request.host_url)
    return success_response({
        "subscriptionUrl": _subscription_url_full(conv, base_url),
        "subscriptionUrlMasked": _subscription_url_masked(conv, base_url),
    })


@bp.post("/api/conversions/<string:conv_id>/rotate-token")
@login_required
def rotate_token_view(conv_id):
    user = get_current_user()
    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)

    raw = request.get_json(silent=True) or {}
    token_days = raw.get("tokenDays")
    rotate_token(conv, token_days=token_days)
    base_url = get_site_base_url(request.host_url)
    return success_response({
        "subscriptionUrl": _subscription_url_full(conv, base_url),
        "subscriptionUrlMasked": _subscription_url_masked(conv, base_url),
        "tokenExpiresAt": conv.token_expires_at.isoformat() if conv.token_expires_at else None,
        "tokenRotatedAt": conv.token_rotated_at.isoformat() if conv.token_rotated_at else None,
    })


@bp.put("/api/conversions/<string:conv_id>/token-expiration")
@login_required
def set_token_expiration(conv_id):
    user = get_current_user()
    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)

    raw = request.get_json(silent=True) or {}
    try:
        payload = TokenExpirationSchema(**raw)
    except ValidationError as exc:
        return error_response(ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
                              details={"fields": exc.errors()}, status_code=422)

    update_token_expiration(conv, token_days=payload.tokenDays)
    token_status = "active"
    if conv.token_expires_at:
        from datetime import datetime, timezone
        if datetime.now(timezone.utc).replace(tzinfo=None) > conv.token_expires_at:
            token_status = "expired"
    return success_response({
        "tokenExpiresAt": conv.token_expires_at.isoformat() if conv.token_expires_at else None,
        "tokenStatus": token_status,
    })


@bp.get("/api/conversions/<string:conv_id>/logs")
@login_required
def get_conversion_logs(conv_id):
    user = get_current_user()
    conv = _get_or_404(conv_id, user.id)
    if conv is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)

    page = int(request.args.get("page", 1))
    page_size = min(int(request.args.get("pageSize", 20)), 100)

    query = (
        db_session.query(ConversionLog)
        .filter_by(conversion_id=conv_id)
        .order_by(ConversionLog.created_at.desc())
    )
    items, total = paginate_query(query, page, page_size)
    return list_response(items, page, page_size, total, serializer=lambda x: {
        "id": x.id,
        "action": x.action,
        "success": x.success,
        "errorCode": x.error_code,
        "errorKey": x.error_key,
        "errorParams": json.loads(x.error_params) if x.error_params else None,
        "nodeCount": x.node_count,
        "createdAt": x.created_at.isoformat() if x.created_at else None,
    })
