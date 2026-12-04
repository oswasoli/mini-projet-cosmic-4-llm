import logging
import os
from functools import wraps

from bson import ObjectId
from flask import jsonify, request

logger = logging.getLogger("fp16_get_shared_conversation")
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


def validate_acronym(value):
    if not isinstance(value, str):
        return False

    value = value.strip()

    return (
        1 <= len(value) <= 32
        and value.isalnum()
    )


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
