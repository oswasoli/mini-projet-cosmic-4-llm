# common.py
import logging
from functools import wraps
from flask import request, jsonify, g
from bson import ObjectId
logger = logging.getLogger(__name__)
def init_logging():
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
            )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
def extract_bearer_token():
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth[len("Bearer "):].strip()
    return token or None
def get_user_id_from_token(token):
    # Placeholder token resolution. Replace with real JWT/session lookup.
    if not token:
        return None
    # Convention: token maps to user_id string. Replace with secure validation.
    return token
def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = extract_bearer_token()
        if not token:
            logger.warning("Authentication required: missing bearer token")
            return jsonify({"error": "Authentication required"}), 401
        user_id = get_user_id_from_token(token)
        if not user_id:
            logger.warning("Authentication required: invalid bearer token")
            return jsonify({"error": "Authentication required"}), 401
        g.user_id = user_id
        return fn(*args, **kwargs)
    return wrapper
def validate_title(title):
    if not isinstance(title, str):
        return False, "Invalid title"
    trimmed = title.strip()
    if not trimmed:
        return False, "Invalid title"
    if len(trimmed) > 200:
        return False, "Invalid title"
    return True, trimmed
def parse_object_id(value):
    try:
        return ObjectId(value)
    except Exception:
        return None
def log_success(action, user_id, conversation_id):
    logger.info(
        "Success: action=%s user_id=%s conversation_id=%s",
        action, user_id, conversation_id,
        )
def log_failure(action, cause, user_id=None, conversation_id=None):
    logger.warning(
        "Failure: action=%s cause=%s user_id=%s conversation_id=%s",
        action, cause, user_id, conversation_id,
        )
def log_unexpected(action, exc, user_id=None, conversation_id=None):
    logger.exception(
        "Unexpected error: action=%s user_id=%s conversation_id=%s error=%s",
        action, user_id, conversation_id, exc,
        )
