import logging
import re
from datetime import datetime, timezone
from bson import ObjectId
from flask import request
logger = logging.getLogger("app")
class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
def log_success(event, **fields):
    logger.info("event=%s %s", event, _fmt(fields))
def log_failure(event, cause, **fields):
    logger.warning("event=%s cause=%s %s", event, cause, _fmt(fields))
def log_unexpected(event, exc, **fields):
    logger.exception("event=%s error=%r %s", event, exc, _fmt(fields))
def _fmt(fields):
    return " ".join(f"{k}={v!r}" for k, v in fields.items())
def get_bearer_token():
    header = request.headers.get("Authorization", "")
    if not header:
        raise ApiError(401, "authentication_required", "Authentication required")
    parts = header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise ApiError(401, "authentication_required", "Authentication required")
    return parts[1].strip()
def authenticate(users_collection, token):
    if not token:
        raise ApiError(401, "authentication_required", "Authentication required")
    user = users_collection.find_one({"token": token})
    if not user:
        raise ApiError(401, "invalid_token", "Invalid or expired token")
    return user
def require_auth(users_collection):
    token = get_bearer_token()
    return authenticate(users_collection, token)
def validate_object_id(value, field="id"):
    if not isinstance(value, str) or not ObjectId.is_valid(value):
        raise ApiError(400, "invalid_id", f"Invalid {field}")
    return ObjectId(value)
def to_iso(value):
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat()
    return None
def json_error(error):
    return {"error": {"code": error.code, "message": error.message}}, error.status
