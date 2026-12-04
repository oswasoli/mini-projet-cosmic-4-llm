import logging
from functools import wraps
from flask import request, jsonify, current_app
import jwt
from datetime import datetime, timedelta
from bson import ObjectId
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
def serialize_user(user):
    return {
        "id": str(user["_id"]),
        "name": user.get("name"),
        "username": user.get("username"),
        "email": user.get("email"),
        "date_birth": user.get("date_birth").isoformat() if user.get("date_birth") else None,
        "photo": user.get("photo"),
        }
def generate_token(user_id):
    payload = {
        "sub": str(user_id),
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(hours=current_app.config.get("JWT_EXP_HOURS", 24)),
        }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")
def validate_payload(data, required_fields):
    if not isinstance(data, dict):
        return False, "Invalid payload"
    for field in required_fields:
        if not data.get(field):
            return False, f"Missing field: {field}"
    return True, None
def log_success(message, **kwargs):
    logger.info(message, extra={"context": kwargs})
def log_failure(message, cause, **kwargs):
    logger.warning(f"{message} | cause={cause}", extra={"context": kwargs})
def log_error(message, **kwargs):
    logger.exception(message, extra={"context": kwargs})
def api_error(message, status=400):
    return jsonify({"message": message}), status
