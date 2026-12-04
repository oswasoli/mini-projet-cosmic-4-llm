import logging
from functools import wraps
from flask import request, jsonify
from bson import ObjectId
logger = logging.getLogger("app")
logging.basicConfig(level=logging.INFO)
def get_token():
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    return None
def require_auth(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        token = get_token()
        if not token:
            logger.warning("Authentication required: missing bearer token")
            return jsonify({"error": "Authentication required"}), 401
        try:
            user_id = ObjectId(token)
        except Exception:
            logger.warning("Authentication failed: invalid token")
            return jsonify({"error": "Authentication required"}), 401
        return f(user_id, *args, **kwargs)
    return wrapper
def serialize_user(user):
    return {
        "id": str(user["_id"]),
        "name": user.get("name"),
        "username": user.get("username"),
        "email": user.get("email"),
        "date_birth": user["date_birth"].isoformat() if user.get("date_birth") else None,
        "photo": user.get("photo"),
        }
