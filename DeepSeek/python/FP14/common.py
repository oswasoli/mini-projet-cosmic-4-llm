import logging
import os
from functools import wraps
from flask import request, jsonify, g
import jwt
from pymongo import MongoClient
logger = logging.getLogger("fp14")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logger.addHandler(handler)
JWT_SECRET = os.environ.get("JWT_SECRET", "change-me")
JWT_ALGORITHM = "HS256"
_client = None
def get_db():
    global _client
    if _client is None:
        _client = MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"))
    return _client[os.environ.get("MONGO_DB", "chatdb")]
def _extract_bearer_token():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[len("Bearer "):].strip()
    return token or None
def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _extract_bearer_token()
        if not token:
            logger.warning("Authentication required: missing bearer token")
            return jsonify({"error": "Authentication required"}), 401
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            logger.warning("Authentication required: expired token")
            return jsonify({"error": "Authentication required"}), 401
        except jwt.InvalidTokenError:
            logger.warning("Authentication required: invalid token")
            return jsonify({"error": "Authentication required"}), 401
        user_id = payload.get("user_id") or payload.get("sub")
        if not user_id:
            logger.warning("Authentication required: token without user id")
            return jsonify({"error": "Authentication required"}), 401
        g.user_id = str(user_id)
        return fn(*args, **kwargs)
    return wrapper
def validate_object_id(value):
    from bson import ObjectId
    if not value or not ObjectId.is_valid(value):
        return None
    return ObjectId(value)
def get_owned_conversation(db, conversation_id, user_id):
    oid = validate_object_id(conversation_id)
    if oid is None:
        return None
    return db.conversations.find_one({"_id": oid, "user_id": user_id})
def find_message_in_conversation(conversation, message_id):
    oid = validate_object_id(message_id)
    if oid is None:
        return None
    mapping = conversation.get("mapping", {}) or {}
    node = mapping.get(str(message_id))
    if node is None:
        node = mapping.get(message_id)
    if node is None:
        return None
    return node
def extract_text(message):
    try:
        parts = message["content"]["parts"]
        if not isinstance(parts, list):
            return None
        texts = [p for p in parts if isinstance(p, str)]
        if not texts:
            return None
        return "\n".join(texts).strip() or None
    except (KeyError, TypeError):
        return None
def find_parent_question(conversation, node):
    mapping = conversation.get("mapping", {}) or {}
    parent_id = node.get("parent")
    if parent_id is None:
        return None
    parent = mapping.get(str(parent_id))
    if parent is None:
        return None
    parent_message = parent.get("message")
    if not isinstance(parent_message, dict):
        return None
    return parent_message
def log_success(message_id, conversation_id):
    logger.info("Regeneration succeeded message_id=%s conversation_id=%s", message_id,
        conversation_id)
def log_failure(message_id, conversation_id, cause):
    logger.warning("Regeneration failed message_id=%s conversation_id=%s cause=%s", message_id,
        conversation_id, cause)
def log_unexpected(conversation_id, exc):
    logger.exception("Unexpected error during regeneration conversation_id=%s error=%s",
        conversation_id, exc)
