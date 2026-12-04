# common.py
import logging
import os
from functools import wraps
from flask import request, jsonify
from pymongo import MongoClient
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
_client = None
def get_db():
    global _client
    if _client is None:
        _client = MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"))
    return _client[os.environ.get("MONGO_DB", "app_db")]
def get_bearer_token():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[len("Bearer "):].strip()
    return token or None
def resolve_user(token):
    if not token:
        return None
    user = get_db().users.find_one({"token": token})
    return str(user["_id"]) if user else None
def require_auth(handler):
    @wraps(handler)
    def wrapper(*args, **kwargs):
        token = get_bearer_token()
        if not token:
            logger.warning("Authentication required: missing bearer token")
            return jsonify({"error": "Authentication required"}), 401
        user_id = resolve_user(token)
        if not user_id:
            logger.warning("Authentication required: invalid bearer token")
            return jsonify({"error": "Authentication required"}), 401
        return handler(user_id, *args, **kwargs)
    return wrapper
def log_success(action, user_id, **details):
    logger.info("Success action=%s user_id=%s details=%s", action, user_id, details)
def log_failure(action, user_id, cause, **details):
    logger.error("Failure action=%s user_id=%s cause=%s details=%s", action, user_id, cause, details)
def log_unexpected(action, user_id, exc):
    logger.exception("Unexpected error action=%s user_id=%s error=%s", action, user_id, exc)
