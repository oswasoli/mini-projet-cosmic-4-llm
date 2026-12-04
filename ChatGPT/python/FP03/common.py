import logging
import os
import re
from datetime import datetime, date

from flask import jsonify
from werkzeug.security import generate_password_hash

logger = logging.getLogger("fp03_register")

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


def log_success(email):
    logger.info("Registration successful: email=%s", email)


def log_failure(cause, email=None):
    logger.warning(
        "Registration failed: cause=%s email=%s",
        cause,
        email
    )


def log_unexpected_error():
    logger.exception("Unexpected registration error")


def validate_email(email):
    pattern = r"^[\w.+-]+@[\w-]+\.[\w.-]+$"
    return bool(re.fullmatch(pattern, email))


def validate_password(password):
    return (
        len(password) >= 8
        and re.search(r"[A-Z]", password)
        and re.search(r"[a-z]", password)
        and re.search(r"\d", password)
    )


def validate_name(name):
    return (
        bool(name)
        and len(name.strip()) >= 2
        and bool(re.fullmatch(r"[A-Za-zÀ-ÿ\s'-]+", name))
    )


def validate_username(username):
    return bool(
        re.fullmatch(r"[A-Za-z0-9_]{3,30}", username)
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
        return True

    allowed_types = {"image/png", "image/jpeg"}

    if photo.mimetype not in allowed_types:
        return False

    photo.stream.seek(0, os.SEEK_END)
    size = photo.stream.tell()
    photo.stream.seek(0)

    return size <= 2 * 1024 * 1024


def hash_password(password):
    return generate_password_hash(password)
