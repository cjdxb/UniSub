"""System setup/initialization endpoints.

Initialization itself is performed by the administrator through the
`uv run flask --app run init-admin` command at deploy time (see app/cli.py).
This module only exposes a read-only status endpoint so the frontend can
detect whether the system has been initialized yet.
"""
from flask import Blueprint

from app.errors import success_response
from app.services.setup_service import is_initialized

bp = Blueprint("setup", __name__)


@bp.get("/api/setup/status")
def setup_status():
    return success_response({"initialized": is_initialized()})
