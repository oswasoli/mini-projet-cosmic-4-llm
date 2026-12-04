import os
import jwt
import logging

from functools import wraps
from flask import request, jsonify
from bson import ObjectId
from bson.errors import InvalidId

JWT_SECRET = os.environ.get(
    "JWT_SECRET",
    "change-me-in-production"
)

JWT_ALGORITHM = "HS256"

logger = logging.getLogger("fp05_account")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def error_response(message, status_code):
    return jsonify({"error": message}), status_code


def success_response(message, data, status_code=200):
    return jsonify({
        "message": message,
        **data
    }), status_code


def get_current_user_id():
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split(" ", 1)[1].strip()

    if not token:
        return None

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM]
        )

        user_id = payload.get("user_id")

        if not user_id:
            return None

        return ObjectId(user_id)

    except (jwt.InvalidTokenError, InvalidId, TypeError, ValueError):
        return None


def require_authentication(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        user_id = get_current_user_id()

        if user_id is None:
            log_failure("Authentication required")
            return error_response(
                "Authentication required",
                401
            )

        return func(user_id, *args, **kwargs)

    return wrapper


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


def log_success(user_id):
    logger.info(
        "Account retrieved successfully: user_id=%s",
        user_id
    )


def log_failure(cause):
    logger.warning(
        "Account retrieval failed: cause=%s",
        cause
    )


def log_unexpected_error():
    logger.exception(
        "Unexpected error while retrieving account"
    )
