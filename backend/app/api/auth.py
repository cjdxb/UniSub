"""Authentication endpoints."""
from flask import Blueprint, request, session
from pydantic import ValidationError

from app.errors import success_response, error_response, ErrorCode
from app.extensions import db_session
from app.models.user import User
from app.schemas.auth import LoginSchema
from app.services.auth_service import verify_password, get_current_user, login_required
from app.services.setup_service import is_initialized

bp = Blueprint("auth", __name__)


@bp.post("/api/auth/login")
def login():
    if not is_initialized():
        session.clear()
        return error_response(
            ErrorCode.INVALID_CREDENTIALS, "error.invalidCredentials", status_code=401
        )

    raw = request.get_json(silent=True) or {}
    try:
        payload = LoginSchema(**raw)
    except ValidationError as exc:
        return error_response(
            ErrorCode.VALIDATION_FAILED, "error.validation.invalidInput",
            details={"fields": exc.errors()}, status_code=422
        )

    user = db_session.query(User).filter_by(username=payload.username).first()

    # Deliberate: same error message for wrong username or password
    if user is None or not verify_password(payload.password, user.password_hash):
        return error_response(
            ErrorCode.INVALID_CREDENTIALS, "error.invalidCredentials", status_code=401
        )

    if user.status != "active":
        return error_response(
            ErrorCode.FORBIDDEN, "error.accountDisabled", status_code=403
        )

    session["user_id"] = user.id
    return success_response(user.to_dict())


@bp.post("/api/auth/logout")
def logout():
    """Clear any existing session.

    Logout is intentionally idempotent: clients should be able to leave the
    authenticated UI even when the server-side session has already expired.
    """
    session.clear()
    return success_response({})


@bp.get("/api/auth/me")
@login_required
def me():
    user = get_current_user()
    return success_response(user.to_dict())
