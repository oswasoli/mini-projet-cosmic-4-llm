import logging
import os
from functools import wraps

import jwt
from bson import ObjectId
from flask import jsonify, request

JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")

logger = logging.getLogger("fp17_feedback")

if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )


def error_response(message, status_code):
    return jsonify({"error": message}), status_code


def get_user_id():
    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        return None

    token = authorization.split(" ", 1)[1].strip()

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

        return str(user_id)

    except jwt.InvalidTokenError:
        return None


def require_authentication(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        user_id = get_user_id()

        if not user_id:
            logger.warning(
                "Feedback request failed: authentication required"
            )
            return error_response("Authentication required", 401)

        request.user_id = user_id
        return function(*args, **kwargs)

    return wrapper


def validate_object_id(value):
    return isinstance(value, str) and ObjectId.is_valid(value)


def validate_rating(rating):
    return rating in ("like", "dislike")


def serialize_feedback(feedback):
    return {
        "id": str(feedback["_id"]),
        "user_id": str(feedback["user_id"]),
        "conversation_id": str(feedback["conversation_id"]),
        "message_id": str(feedback["message_id"]),
        "rating": feedback["rating"],
        "created_at": feedback["created_at"].isoformat(),
        "updated_at": feedback["updated_at"].isoformat()
    }
