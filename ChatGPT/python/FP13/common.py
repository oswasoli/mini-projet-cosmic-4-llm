import logging
import os
from functools import wraps

import jwt
from bson import ObjectId
from flask import jsonify, request

JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")

logger = logging.getLogger("fp13_generate_response")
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


def validate_text(value):
    return isinstance(value, str) and bool(value.strip())


def validate_file(file_data):
    if file_data is None:
        return True, None

    if not isinstance(file_data, dict):
        return False, "Invalid file format"

    name = file_data.get("name")
    content = file_data.get("content")

    if not isinstance(name, str) or not name.strip():
        return False, "File name is required"

    extension = os.path.splitext(name)[1].lower()

    if extension not in {".txt", ".md", ".csv"}:
        return False, "Only .txt, .md and .csv files are allowed"

    if not isinstance(content, str):
        return False, "File content must be text"

    if len(content) > 20000:
        return False, "File content must not exceed 20000 characters"

    return True, {
        "name": name.strip(),
        "content": content
    }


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


def get_request_data():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {}

    return data


def serialize_datetime(value):
    return value.isoformat() if hasattr(value, "isoformat") else value
