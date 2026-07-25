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
    get_or_fetch_source_nodes,
    update_source_subscription,
    SourceSubscriptionError,
)
from app.services.safe_fetcher import FetchError
from app.parsers.detector import DetectionError
from app.services.subscription_cache import invalidate_cached_source_nodes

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
            node_cache_ttl_seconds=payload.nodeCacheTtlSeconds,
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
        src = update_source_subscription(src, payload.model_dump(exclude_unset=True))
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
    invalidate_cached_source_nodes(src.id)
    db_session.delete(src)
    db_session.commit()
    return success_response({})


@bp.post("/api/source-subscriptions/<string:src_id>/refresh")
@login_required
def refresh_source_subscription(src_id):
    """Force a fresh fetch, parse the nodes, and replace their cache."""
    user = get_current_user()
    src = _get_or_404(src_id, user.id)
    if src is None:
        return error_response(ErrorCode.NOT_FOUND, "error.notFound", status_code=404)

    try:
        nodes, _cache_hit = get_or_fetch_source_nodes(src, force=True)
        from datetime import datetime, timezone
        src.last_fetch_at = datetime.now(timezone.utc).replace(tzinfo=None)
        if not nodes:
            src.last_error_code = ErrorCode.EMPTY_SUBSCRIPTION
            src.last_error_message = "Source subscription contains no supported proxy nodes"
            db_session.commit()
            return error_response(
                ErrorCode.EMPTY_SUBSCRIPTION,
                "errors.empty_subscription",
                status_code=400,
            )
        src.last_error_code = None
        src.last_error_message = None
        db_session.commit()
        return success_response({
            "nodeCount": len(nodes),
            "types": list({n["type"] for n in nodes}),
            "sampleNodeNames": [
                node.get("name", "") for node in nodes[:5] if node.get("name")
            ],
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
    except (ValueError, RuntimeError) as exc:
        # Includes an unreadable stored URL or an invalid/missing encryption
        # key. Return a structured error instead of leaking a generic 500.
        src.last_error_code = ErrorCode.CONFIG_VALIDATION_FAILED
        src.last_error_message = str(exc)
        db_session.commit()
        return error_response(
            ErrorCode.CONFIG_VALIDATION_FAILED,
            "errors.config_validation_failed",
            status_code=400,
        )
