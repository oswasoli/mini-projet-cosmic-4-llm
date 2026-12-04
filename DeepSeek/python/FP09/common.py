import logging
import os
from datetime import datetime
from bson import ObjectId
from flask import request
from pymongo import MongoClient
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("fp09")
_mongo = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
db = _mongo[os.getenv("MONGO_DB", "app")]
# ---------- Auth ----------
def get_user_from_token():
    """Return user_id (str) if a valid bearer token is present, else None."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[len("Bearer "):].strip()
    if not token:
        return None
    session = db.sessions.find_one({"token": token})
    if not session:
        return None
    return str(session["user_id"])
def require_auth():
    """Return (user_id, error_response, status). error_response is None on success."""
    user_id = get_user_from_token()
    if not user_id:
        return None, {"error": "Authentication required"}, 401
    return user_id, None, None
# ---------- Validation ----------
def validate_title(title):
    """Return (clean_title, error_message)."""
    if not isinstance(title, str):
        return None, "Title is required and must be a string"
    clean = title.strip()
    if not (1 <= len(clean) <= 100):
        return None, "Title must be between 1 and 100 characters"
    return clean, None
# ---------- Logging ----------
def log_success(user_id, conversation_id):
    logger.info("Conversation created user_id=%s conversation_id=%s", user_id, conversation_id)
def log_failure(user_id, cause):
    logger.warning("Conversation creation failed user_id=%s cause=%s", user_id, cause)
def log_unexpected(user_id, exc):
    logger.exception("Unexpected error creating conversation user_id=%s", user_id, exc_info=exc)
