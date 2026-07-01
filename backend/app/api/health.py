"""Health check endpoint."""
from flask import Blueprint
from app.errors import success_response

bp = Blueprint("health", __name__)


@bp.get("/api/health")
def health():
    return success_response({"status": "ok"})
