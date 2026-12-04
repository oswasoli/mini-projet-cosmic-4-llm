import os
import logging
import jwt

from datetime import datetime, timedelta
from flask import jsonify

JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = "HS256"


def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )
    return logging.getLogger("fp02_external_login")


logger = configure_logging()


def generate_token(user_id):
    payload = {
        "user_id": str(user_id),
        "exp": datetime.utcnow() + timedelta(hours=24)
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )


def error_response(message, status_code):
    return jsonify({"error": message}), status_code


def success_response(message, data, status_code=200):
    return jsonify({
        "message": message,
        **data
    }), status_code


def log_success(user_id):
    logger.info(
        "External login successful: user_id=%s",
        user_id
    )


def log_failure(cause):
    logger.warning(
        "External login failed: cause=%s",
        cause
    )


def log_unexpected_error():
    logger.exception(
        "Unexpected error during external login"
    )


def serialize_user(user):
    return {
        "id": str(user["_id"]),
        "name": user.get("name"),
        "username": user.get("username"),
        "email": user.get("email"),
        "date_birth": (
            user["date_birth"].isoformat()
            if user.get("date_birth") else None
        ),
        "photo": user.get("photo")
    }
