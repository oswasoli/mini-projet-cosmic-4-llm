import logging
import os
from functools import wraps

import jwt
from bson import ObjectId
from flask import jsonify, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError

JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
DATABASE_NAME = os.environ.get("DATABASE_NAME", "llm_database")

client = MongoClient(MONGO_URI)
db = client[DATABASE_NAME]
conversations_collection = db["conversations"]

logger = logging.getLogger("fp12_get_conversation")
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


def serialize_value(value):
    if isinstance(value, ObjectId):
        return str(value)

    if isinstance(value, dict):
        return {
            key: serialize_value(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [serialize_value(item) for item in value]

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value


def serialize_conversation(conversation):
    return {
        "id": str(conversation["_id"]),
        "user_id": str(conversation["user_id"]),
        "title": conversation.get("title", ""),
        "created_at": serialize_value(conversation.get("created_at")),
        "updated_at": serialize_value(conversation.get("updated_at")),
        "mapping": serialize_value(conversation.get("mapping", {}))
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

            if not user_id:
                log_failure("Authentication failed", "Missing user_id in token")
                return error_response("Authentication required", 401)

            if not ObjectId.is_valid(str(user_id)):
                log_failure("Authentication failed", "Invalid user_id in token")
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


def handle_database_error(exc):
    log_failure("Database operation failed", exc)
    return error_response("Unable to retrieve conversation", 500)


def handle_unexpected_error():
    log_unexpected("Unexpected error while retrieving conversation")
    return error_response("Internal server error", 500)
