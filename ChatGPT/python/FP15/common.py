import logging
import os
from functools import wraps

import jwt
from bson import ObjectId
from flask import jsonify, request

JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")

logger = logging.getLogger("fp15_share_conversation")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    )
    logger.addHandler(handler)


def log_success(message):
    logger.info(message)


def log_failure(message, cause):
    logger.warning("%s. Cause: %s", message, cause)


def log_unexpected(message):
    logger.exception(message)


def error_response(message, status_code):
    return jsonify({"error": message}), status_code


def validate_object_id(value):
    return isinstance(value, str) and ObjectId.is_valid(value)


def require_authentication(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        authorization = request.headers.get("Authorization", "")

        if not authorization.startswith("Bearer "):
            log_failure("Authentication failed", "Missing bearer token")
            return error_response("Authentication required", 401)

        token = authorization.split(" ", 1)[1].strip()

        if not token:
            log_failure("Authentication failed", "Empty bearer token")
            return error_response("Authentication required", 401)

        try:
            payload = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=[JWT_ALGORITHM]
            )

            user_id = payload.get("user_id")

            if not user_id or not ObjectId.is_valid(str(user_id)):
                log_failure("Authentication failed", "Invalid user identity")
                return error_response("Authentication required", 401)

            request.current_user_id = str(user_id)

        except jwt.ExpiredSignatureError:
            log_failure("Authentication failed", "Expired token")
            return error_response("Authentication required", 401)

        except jwt.InvalidTokenError as exc:
            log_failure("Authentication failed", exc)
            return error_response("Authentication required", 401)

        return function(*args, **kwargs)

    return wrapper
