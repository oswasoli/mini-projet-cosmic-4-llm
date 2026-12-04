import os
import re
import jwt
import logging

from functools import wraps
from flask import request, jsonify
from bson import ObjectId


JWT_SECRET = os.environ.get(
    "JWT_SECRET",
    "change-me-in-production"
)

JWT_ALGORITHM = "HS256"

logger = logging.getLogger("fp10_rename_conversations")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# -------------------------
# Response helpers
# -------------------------

def error_response(message, status_code):
    return jsonify({"error": message}), status_code


def success_response(message, data, status_code=200):
    return jsonify({
        "message": message,
        **data
    }), status_code


# -------------------------
# Authentication helpers
# -------------------------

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

        if not user_id or not ObjectId.is_valid(user_id):
            return None

        return ObjectId(user_id)

    except (jwt.InvalidTokenError, TypeError, ValueError):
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


# -------------------------
# Validation helpers
# -------------------------

def validate_title(title):

    if not isinstance(title, str):
        return False

    title = title.strip()

    return 1 <= len(title) <= 100


def validate_object_id(value):

    return isinstance(value, str) and ObjectId.is_valid(value)


# -------------------------
# Logging helpers
# -------------------------

def log_success(user_id, conversation_id):

    logger.info(
        "Conversation renamed successfully: user_id=%s conversation_id=%s",
        user_id,
        conversation_id
    )


def log_failure(cause, user_id=None, conversation_id=None):

    logger.warning(
        "Conversation rename failed: cause=%s user_id=%s conversation_id=%s",
        cause,
        user_id,
        conversation_id
    )


def log_unexpected_error():

    logger.exception(
        "Unexpected error while renaming conversation"
    )


# -------------------------
# Serialization helper
# -------------------------

def serialize_conversation(conversation):

    return {
        "id": str(conversation["_id"]),
        "user_id": str(conversation["user_id"]),
        "title": conversation["title"],
        "created_at": conversation["created_at"].isoformat(),
        "updated_at": conversation["updated_at"].isoformat(),
        "mapping": conversation.get("mapping", {})
    }
