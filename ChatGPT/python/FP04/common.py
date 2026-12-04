import os
import re
import logging
import jwt

from datetime import datetime, timedelta, date
from flask import jsonify

JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = "HS256"

logger = logging.getLogger("fp04_external_register")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def error_response(message, status_code):
    return jsonify({"error": message}), status_code


def success_response(message, data, status_code=201):
    return jsonify({
        "message": message,
        **data
    }), status_code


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


def validate_birth_date(value):
    try:
        birth_date = date.fromisoformat(value)

        if birth_date > date.today():
            return None

        return datetime.combine(
            birth_date,
            datetime.min.time()
        )

    except (ValueError, TypeError):
        return None


def validate_photo(photo):
    if not photo or not photo.filename:
        return False

    extension = os.path.splitext(photo.filename)[1].lower()

    allowed_extensions = {".png", ".jpg", ".jpeg"}

    if extension not in allowed_extensions:
        return False

    if photo.mimetype not in {"image/png", "image/jpeg"}:
        return False

    photo.stream.seek(0, os.SEEK_END)
    size = photo.stream.tell()
    photo.stream.seek(0)

    return size <= 2 * 1024 * 1024


def log_success(email):
    logger.info(
        "External registration successful: email=%s",
        email
    )


def log_failure(cause, email=None):
    logger.warning(
        "External registration failed: cause=%s email=%s",
        cause,
        email
    )


def log_unexpected_error():
    logger.exception(
        "Unexpected error during external registration"
    )


def serialize_user(user, user_id):
    return {
        "id": str(user_id),
        "name": user.get("name"),
        "username": user.get("username"),
        "email": user.get("email"),
        "date_birth": user["date_birth"].isoformat(),
        "photo": user.get("photo")
    }
