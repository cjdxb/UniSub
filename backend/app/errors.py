"""Error codes and response helpers."""
from flask import jsonify


# ── Error code constants ──────────────────────────────────────────────────────

class ErrorCode:
    # Auth / access
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    ALREADY_INITIALIZED = "ALREADY_INITIALIZED"
    SERVER_ERROR = "SERVER_ERROR"

    # Token
    TOKEN_INVALID = "TOKEN_INVALID"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"

    # URL / network
    INVALID_URL = "INVALID_URL"
    BLOCKED_PRIVATE_HOST = "BLOCKED_PRIVATE_HOST"
    FETCH_TIMEOUT = "FETCH_TIMEOUT"
    FETCH_FAILED = "FETCH_FAILED"
    FETCH_TOO_LARGE = "FETCH_TOO_LARGE"

    # Subscription / parsing
    INVALID_BASE64 = "INVALID_BASE64"
    UNSUPPORTED_SUBSCRIPTION_FORMAT = "UNSUPPORTED_SUBSCRIPTION_FORMAT"
    EMPTY_SUBSCRIPTION = "EMPTY_SUBSCRIPTION"
    NO_SOURCE_SUBSCRIPTION_SELECTED = "NO_SOURCE_SUBSCRIPTION_SELECTED"
    SOURCE_SUBSCRIPTION_NOT_FOUND = "SOURCE_SUBSCRIPTION_NOT_FOUND"
    UNSUPPORTED_PROTOCOL = "UNSUPPORTED_PROTOCOL"
    PARTIAL_PARSE_FAILED = "PARTIAL_PARSE_FAILED"

    # Node pipeline / YAML
    NODE_NAME_CONFLICT_UNRESOLVED = "NODE_NAME_CONFLICT_UNRESOLVED"
    YAML_GENERATE_FAILED = "YAML_GENERATE_FAILED"
    CONFIG_VALIDATION_FAILED = "CONFIG_VALIDATION_FAILED"

    # Rules
    RULE_IN_USE = "RULE_IN_USE"


# ── Response builder helpers ──────────────────────────────────────────────────

def success_response(data=None, status_code=200):
    """Return a standard success response."""
    return jsonify({"success": True, "data": data if data is not None else {}}), status_code


def error_response(code: str, message_key: str = None, message_params: dict = None,
                   details: dict = None, status_code: int = 400):
    """Return a standard error response."""
    error = {"code": code}
    if message_key:
        error["messageKey"] = message_key
    if message_params:
        error["messageParams"] = message_params
    if details:
        error["details"] = details
    return jsonify({"success": False, "error": error}), status_code


def list_response(items, page: int, page_size: int, total: int, serializer=None):
    """Return a paginated list response."""
    if serializer:
        items = [serializer(i) for i in items]
    return jsonify({
        "success": True,
        "data": {
            "items": items,
            "page": page,
            "pageSize": page_size,
            "total": total,
        }
    }), 200


def paginate_query(query, page: int, page_size: int):
    """Apply pagination to a SQLAlchemy query and return (items, total)."""
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return items, total
