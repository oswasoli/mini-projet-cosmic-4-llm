import os
import jwt
import logging

from functools import wraps
from flask import request, jsonify
from bson import ObjectId
from werkzeug.security import check_password_hash


JWT_SECRET = os.environ.get(
    "JWT_SECRET",
    "change-me-in-production"
)

JWT_ALGORITHM = "HS256"

logger = logging.getLogger("fp07_delete_account")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# -------------------------
# Response helpers
# -------------------------

def error_response(message, status_code):
    return jsonify({"error": message}), status_code


def success_response(message, status_code=200):
    return jsonify({"message": message}), status_code


# -------------------------
# Authentication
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
# Password validation
# -------------------------

def validate_password(password):

    return (
        isinstance(password, str)
        and bool(password.strip())
    )


def verify_password(password, stored_password):

    if not password or not stored_password:
        return False

    try:
        return check_password_hash(
            stored_password,
            password
        )

    except (ValueError, TypeError):
        return False


# -------------------------
# Logging helpers
# -------------------------

def log_success(user_id):

    logger.info(
        "Account deleted successfully: user_id=%s",
        user_id
    )


def log_failure(cause, user_id=None):

    logger.warning(
        "Account deletion failed: cause=%s user_id=%s",
        cause,
        user_id
    )


def log_unexpected_error():

    logger.exception(
        "Unexpected error while deleting account"
    )
