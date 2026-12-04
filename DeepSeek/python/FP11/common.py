# common.py
import logging
from functools import wraps
from flask import request, jsonify, g
from bson import ObjectId
from bson.errors import InvalidId
logger = logging.getLogger("fp11")
logging.basicConfig(level=logging.INFO)
def get_db():
    from app import db
    return db
def extract_bearer_token(auth_header):
    if not auth_header:
        return None
    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]
def require_auth(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        token = extract_bearer_token(request.headers.get("Authorization"))
        if not token:
            return jsonify({"message": "Authentication required"}), 401
        user_id = resolve_user_id(token)
        if not user_id:
            return jsonify({"message": "Authentication required"}), 401
        g.user_id = user_id
        return f(*args, **kwargs)
    return wrapper
def resolve_user_id(token):
    from app import auth_service
    try:
        return auth_service.verify_token(token)
    except Exception:
        return None
def parse_object_id(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None
def log_success(message, **fields):
    logger.info(message, extra=fields)
def log_failure(message, cause, **fields):
    logger.warning("%s: %s", message, cause, extra=fields)
def log_unexpected(message, exc, **fields):
    logger.exception("%s: %s", message, exc, extra=fields)
