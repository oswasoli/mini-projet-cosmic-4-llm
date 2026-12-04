# common.py
import logging
from functools import wraps
from bson import ObjectId
from flask import jsonify, request
logger = logging.getLogger(__name__)
class ApiError(Exception):
    def __init__(self, message, status=400, code="error"):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        )
def get_bearer_token():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise ApiError("Authentication required", status=401, code="auth_required")
    token = header[len("Bearer "):].strip()
    if not token:
        raise ApiError("Authentication required", status=401, code="auth_required")
    return token
def authenticate_user():
    token = get_bearer_token()
    user_id = resolve_user_id(token)
    if not user_id:
        raise ApiError("Authentication required", status=401, code="auth_required")
    return user_id
def resolve_user_id(token):
    # Placeholder for real token validation (JWT/session lookup).
    from flask import current_app
    resolver = current_app.config.get("TOKEN_RESOLVER")
    if resolver is None:
        raise ApiError("Authentication required", status=401, code="auth_required")
    return resolver(token)
def parse_object_id(value, field="id"):
    if not ObjectId.is_valid(value):
        raise ApiError(f"Invalid {field}", status=400, code="invalid_id")
    return ObjectId(value)
def serialize_datetime(value):
    return value.isoformat() if value is not None else None
def serialize_message(message):
    if not message:
        return None
    content = message.get("content") or {}
    author = message.get("author") or {}
    return {
        "id": str(message.get("_id")) if message.get("_id") is not None else None,
        "user_id": message.get("user_id"),
        "content": {
        "content_type": content.get("content_type"),
        "parts": content.get("parts", []),
        },
        "author": {
        "role": author.get("role"),
        "name": author.get("name"),
        },
        "created_at": serialize_datetime(message.get("created_at")),
        "updated_at": serialize_datetime(message.get("updated_at")),
        }
def serialize_mapping(mapping):
    if not mapping:
        return None
    return {
        "id": str(mapping.get("_id")) if mapping.get("_id") is not None else None,
        "parent": mapping.get("parent"),
        "children": mapping.get("children", []),
        "message": serialize_message(mapping.get("message")),
        }
def serialize_conversation(conversation):
    return {
        "id": str(conversation.get("_id")),
        "user_id": conversation.get("user_id"),
        "title": conversation.get("title"),
        "created_at": serialize_datetime(conversation.get("created_at")),
        "updated_at": serialize_datetime(conversation.get("updated_at")),
        "mapping": [
        serialize_mapping(item) for item in conversation.get("mapping", [])
        ],
        }
def log_success(action, **fields):
    logger.info("action=%s status=success %s", action, _format_fields(fields))
def log_failure(action, cause, **fields):
    logger.warning("action=%s status=failure cause=%s %s", action, cause, _format_fields(fields))
def log_unexpected(action, exc, **fields):
    logger.exception("action=%s status=error cause=%s %s", action, exc, _format_fields(fields))
def _format_fields(fields):
    return " ".join(f"{key}={value}" for key, value in fields.items())
def handle_api_error(exc):
    return jsonify({"error": {"code": exc.code, "message": exc.message}}), exc.status
def error_handler(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ApiError as exc:
            return handle_api_error(exc)
        except Exception as exc: # noqa: BLE001
            log_unexpected(func.__name__, exc)
            return jsonify(
                {"error": {"code": "internal_error", "message": "Unexpected error"}}
                ), 500
    return wrapper
