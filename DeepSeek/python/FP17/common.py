# common.py
import logging
import os
from datetime import datetime
from bson import ObjectId
from flask import request, jsonify, g
from pymongo import MongoClient
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "app")
_client = MongoClient(MONGO_URI)
db = _client[DB_NAME]
messages_collection = db["messages"]
conversations_collection = db["conversations"]
feedback_collection = db["message_feedback"]
def get_token():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    return header[7:].strip() or None
def authenticate():
    """Return (user_id, error_response). Validates bearer token."""
    token = get_token()
    if not token:
        return None, (jsonify({"error": "Authentication required"}), 401)
    user_id = resolve_user_from_token(token)
    if not user_id:
        return None, (jsonify({"error": "Authentication required"}), 401)
    g.user_id = user_id
    return user_id, None
def resolve_user_from_token(token):
    """Placeholder token -> user resolution. Replace with real auth."""
    if not token:
        return None
    if token.startswith("user:"):
        return token[5:]
    return token
def parse_object_id(value):
    try:
        return ObjectId(value)
    except Exception:
        return None
def validate_rating(rating):
    return rating in ("like", "dislike")
def utcnow():
    return datetime.utcnow()
def log_success(action, **fields):
    logger.info("SUCCESS %s %s", action, fields)
def log_failure(action, cause, **fields):
    logger.warning("FAILURE %s cause=%s %s", action, cause, fields)
def log_error(action, exc, **fields):
    logger.exception("UNEXPECTED %s %s error=%s", action, fields, exc)
def error_response(message, status):
    return jsonify({"error": message}), status
def message_response(payload, status=200):
    return jsonify({"message": payload}), status
