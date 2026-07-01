"""Public subscription output endpoint - GET /sub/{token}."""
import logging
from flask import Blueprint, Response

from app.errors import ErrorCode
from app.services.conversion_service import get_yaml_for_token, ConversionError

logger = logging.getLogger(__name__)

bp = Blueprint("subscription_output", __name__)


@bp.get("/sub/<string:token>")
def serve_subscription(token: str):
    """
    Public endpoint for Clash/Mihomo clients to pull their subscription.
    Authenticates via subscription token only — no login cookie required.
    On success returns raw YAML. On failure returns 403 with minimal body.
    """
    if not token or len(token) > 512:
        return Response("", status=403)

    try:
        yaml_content = get_yaml_for_token(token)
        return Response(
            yaml_content,
            status=200,
            mimetype="application/x-yaml",
            headers={"Content-Disposition": 'attachment; filename="subscription.yaml"'},
        )
    except ConversionError as exc:
        if exc.code == ErrorCode.TOKEN_EXPIRED:
            return Response("", status=403)
        # TOKEN_INVALID or any other error — return 403 without leaking details
        logger.debug("Subscription pull failed: %s", exc.code)
        return Response("", status=403)
    except Exception:
        logger.exception("Unexpected error serving subscription")
        return Response("", status=502)
