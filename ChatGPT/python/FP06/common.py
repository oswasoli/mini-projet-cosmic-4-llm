import os
import re
import jwt
import logging

from datetime import datetime, timedelta, date
from flask import request, jsonify
from bson import ObjectId
from werkzeug.security import generate_password_hash


JWT_SECRET = os.environ.get(
    "JWT_SECRET",
    "change-me-in-production"
)

JWT_ALGORITHM = "HS256"

logger = logging.getLogger("fp06_edit_account")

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

    def wrapper(*args, **kwargs):

        user_id = get_current_user_id()

        if user_id is None:
            log_failure("Authentication required")

            return error_response(
                "Authentication required",
                401
            )

        return func(user_id, *args, **kwargs)

    from functools import wraps
    return wraps(func)(wrapper)


# -------------------------
# Validation helpers
# -------------------------

def validate_email(email):

    pattern = r"^[\w.+-]+@[\w-]+\.[\w.-]+$"

    return bool(re.fullmatch(pattern, email))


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


def validate_password(password):

    return (
        len(password) >= 8
        and bool(re.search(r"[A-Z]", password))
        and bool(re.search(r"[a-z]", password))
        and bool(re.search(r"\d", password))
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

    allowed_extensions = {".png", ".jpg", ".jpeg"}

    extension = os.path.splitext(photo.filename)[1].lower()

    if extension not in allowed_extensions:
        return False

    if photo.mimetype not in {"image/png", "image/jpeg"}:
        return False

    photo.stream.seek(0, os.SEEK_END)
    size = photo.stream.tell()
    photo.stream.seek(0)

    return size <= 2 * 1024 * 1024


def hash_password(password):
    return generate_password_hash(password)


# -------------------------
# Logging helpers
# -------------------------

def log_success(user_id):

    logger.info(
        "Account updated successfully: user_id=%s",
        user_id
    )


def log_failure(cause, user_id=None):

    logger.warning(
        "Account update failed: cause=%s user_id=%s",
        cause,
        user_id
    )


def log_unexpected_error():

    logger.exception(
        "Unexpected error while updating account"
    )


# -------------------------
# User serialization
# -------------------------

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
