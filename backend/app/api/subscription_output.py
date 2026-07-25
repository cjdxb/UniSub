"""Public subscription output endpoint - GET /sub/{token}."""
import logging
from flask import Blueprint, Response

from app.errors import ErrorCode
from app.services.conversion_service import get_config_for_token, ConversionError
from app.services.output_formats import (
    attachment_content_disposition,
    output_format_meta,
)

logger = logging.getLogger(__name__)

bp = Blueprint("subscription_output", __name__)


@bp.get("/sub/<string:token>")
def serve_subscription(token: str):
    """
    Public endpoint for supported clients to pull their platform config.
    Authenticates via subscription token only — no login cookie required.
    On success returns YAML or JSON according to the subscription target.
    """
    if not token or len(token) > 512:
        return Response("", status=403)

    try:
        content, output_format, subscription_name = get_config_for_token(token)
        meta = output_format_meta(output_format)
        return Response(
            content,
            status=200,
            mimetype=meta["mimetype"],
            headers={
                "Content-Disposition": attachment_content_disposition(
                    subscription_name,
                    meta["extension"],
                ),
                "X-UniSub-Output-Format": output_format,
            },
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
