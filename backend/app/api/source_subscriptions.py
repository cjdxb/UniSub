"""Source subscription CRUD endpoints."""
from flask import Blueprint, request
from pydantic import ValidationError

from app.errors import success_response, error_response, list_response, paginate_query, ErrorCode
from app.extensions import db_session
from app.models.source_subscription import SourceSubscription
from app.schemas.source_subscription import (
    CreateSourceSubscriptionSchema,
    UpdateSourceSubscriptionSchema,
)
from app.services.auth_service import login_required, get_current_user
from app.services.source_subscription_service import (
    create_source_subscription,
    update_source_subscription,
    get_url,
    SourceSubscriptionError,
)
from app.services.safe_fetcher import fetch_url, FetchError
from app.parsers.detector import detect_and_parse, DetectionError

bp = Blueprint("source_subscriptions", __name__)


def _get_or_404(src_id, user_id):
    src = db_session.get(SourceSubscription, src_id)
    if src is None or src.user_id != user_id:
        return None
    return src


@bp.get("/api/source-subscriptions")
@login_required
def list_source_subscriptions():
    user = get_current_user()
    page = int(request.args.get("page", 1))
    page_size = min(int(request.args.get("pageSize", 20)), 100)

    query = (
        db_session.query(SourceSubscription)
        .filter_by(user_id=user.id)
        .order_by(SourceSubscription.created_at.desc())
    )
    items, total = paginate_query(query, page, page_size)
    return list_response(items, page, page_size, total, serializer=lambda x: x.to_dict())


@bp.post("/api/source-subscriptions")
@login_required
def create_source_subscription_view():
    user = get_current_user()
    raw = request.get_json(silent=True) or {}
    try:
        payload = CreateSourceSubscriptionSchema(**raw)
    except ValidationError as exc:
        return error_response(
            ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
            details={"fields": exc.errors()}, status_code=422
        )

    try:
        src = create_source_subscription(
            user_id=user.id,
            name=payload.name,
            url=payload.url,
            user_agent=payload.userAgent,
        )
    except SourceSubscriptionError as exc:
        return error_response(exc.code, str(exc), status_code=400)

    return success_response(src.to_dict(), status_code=201)


@bp.get("/api/source-subscriptions/<string:src_id>")
@login_required
def get_source_subscription(src_id):
    user = get_current_user()
    src = _get_or_404(src_id, user.id)
    if src is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    return success_response(src.to_dict())


@bp.put("/api/source-subscriptions/<string:src_id>")
@login_required
def update_source_subscription_view(src_id):
    user = get_current_user()
    src = _get_or_404(src_id, user.id)
    if src is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)

    raw = request.get_json(silent=True) or {}
    try:
        payload = UpdateSourceSubscriptionSchema(**raw)
    except ValidationError as exc:
        return error_response(
            ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
            details={"fields": exc.errors()}, status_code=422
        )

    try:
        src = update_source_subscription(src, payload.model_dump(exclude_none=True))
    except SourceSubscriptionError as exc:
        return error_response(exc.code, str(exc), status_code=400)

    return success_response(src.to_dict())


@bp.delete("/api/source-subscriptions/<string:src_id>")
@login_required
def delete_source_subscription(src_id):
    user = get_current_user()
    src = _get_or_404(src_id, user.id)
    if src is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)
    db_session.delete(src)
    db_session.commit()
    return success_response({})


@bp.post("/api/source-subscriptions/<string:src_id>/test-fetch")
@login_required
def test_fetch(src_id):
    """Fetch the subscription and return basic parse stats."""
    user = get_current_user()
    src = _get_or_404(src_id, user.id)
    if src is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)

    try:
        url = get_url(src)
        raw_data = fetch_url(url, user_agent=src.user_agent)
        nodes = detect_and_parse(raw_data)
        from datetime import datetime, timezone
        src.last_fetch_at = datetime.now(timezone.utc).replace(tzinfo=None)
        src.last_error_code = None
        src.last_error_message = None
        db_session.commit()
        return success_response({
            "nodeCount": len(nodes),
            "types": list({n["type"] for n in nodes}),
        })
    except FetchError as exc:
        src.last_error_code = exc.code
        src.last_error_message = str(exc)
        db_session.commit()
        return error_response(exc.code, str(exc), status_code=400)
    except DetectionError as exc:
        src.last_error_code = exc.code
        src.last_error_message = str(exc)
        db_session.commit()
        return error_response(exc.code, str(exc), status_code=400)
