import logging
from functools import wraps
from flask import request, jsonify, g
from bson import ObjectId
from bson.errors import InvalidId
logger = logging.getLogger("fp13")
logging.basicConfig(level=logging.INFO)
def error_response(message, status):
    """E/CMessage representation for errors."""
    return jsonify({"error": message}), status
def parse_object_id(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None
def get_bearer_token():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[len("Bearer "):].strip()
    return token or None
def authenticate(token, users_collection):
    """Resolve a token to a user document, or None if invalid."""
    if not token:
        return None
    return users_collection.find_one({"token": token})
def require_auth(users_collection):
    """Decorator enforcing a valid bearer token and injecting g.user."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            token = get_bearer_token()
            if not token:
                return error_response("Authentication required", 401)
            user = authenticate(token, users_collection)
            if not user:
                return error_response("Authentication required", 401)
            g.user = user
            return fn(*args, **kwargs)
        return wrapper
    return decorator
def log_success(action, **fields):
    logger.info("success action=%s fields=%s", action, fields)
def log_failure(action, cause, **fields):
    logger.warning("failure action=%s cause=%s fields=%s", action, cause, fields)
def log_unexpected(action, exc, **fields):
    logger.exception("unexpected action=%s fields=%s error=%s", action, fields, exc)
def validate_file(file_data):
    """Validate optional file {name, content}. Returns (ok, name, content, error)."""
    if file_data is None:
        return True, None, None, None
    if not isinstance(file_data, dict):
        return False, None, None, "Invalid file format"
    name = file_data.get("name")
    content = file_data.get("content")
    if not isinstance(name, str) or not isinstance(content, str):
        return False, None, None, "Invalid file format"
    if not name.lower().endswith((".txt", ".md", ".csv")):
        return False, None, None, "Unsupported file type"
    if len(content) > 20000:
        return False, None, None, "File too large"
    return True, name, content, None
