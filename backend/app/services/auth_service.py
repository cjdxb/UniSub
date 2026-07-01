"""Authentication helpers."""
import functools
import logging

from flask import session, g
from werkzeug.security import generate_password_hash, check_password_hash

from app.errors import ErrorCode, error_response

logger = logging.getLogger(__name__)


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, password)


def get_current_user():
    """Load the current user from session into flask.g (cached per request)."""
    if hasattr(g, "_current_user"):
        return g._current_user

    user_id = session.get("user_id")
    if not user_id:
        g._current_user = None
        return None

    from app.extensions import db_session
    from app.models.user import User

    user = db_session.get(User, user_id)
    if user is None or user.status != "active":
        session.clear()
        g._current_user = None
        return None

    g._current_user = user
    return user


def login_required(f):
    """Decorator: require an authenticated session."""
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if user is None:
            return error_response(
                ErrorCode.UNAUTHORIZED, "error.unauthorized", status_code=401
            )
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Decorator: require an admin-role session."""
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if user is None:
            return error_response(
                ErrorCode.UNAUTHORIZED, "error.unauthorized", status_code=401
            )
        if user.role != "admin":
            return error_response(
                ErrorCode.FORBIDDEN, "error.forbidden", status_code=403
            )
        return f(*args, **kwargs)
    return decorated
