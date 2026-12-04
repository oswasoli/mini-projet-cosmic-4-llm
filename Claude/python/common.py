"""Shared helpers: authentication, traceability and profile validation."""
import base64
import binascii
import logging
import re
from datetime import date, datetime, timezone
from functools import wraps

from bson import ObjectId
from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, URLSafeTimedSerializer

logger = logging.getLogger("chatbot")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NAME_RE = re.compile(r"^[^\W\d_][\w' -]{1,49}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,30}$")
PHOTO_RE = re.compile(r"^data:image/(png|jpe?g);base64,(.+)$", re.DOTALL)
MAX_PHOTO_BYTES = 2 * 1024 * 1024
TOKEN_SECONDS = 3600


def db():
    return current_app.config["DB"]


def now():
    return datetime.now(timezone.utc)


def is_oid(value):
    return ObjectId.is_valid(value)


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])


def make_token(user_id):
    return _serializer().dumps(str(user_id))


def require_auth(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        try:
            g.user_id = ObjectId(_serializer().loads(token, max_age=TOKEN_SECONDS))
        except BadSignature:
            return jsonify({"error": "Authentication required"}), 401
        return view(*args, **kwargs)
    return wrapper


def traced(operation):
    """Log success, failure (with its cause) and unexpected errors."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            try:
                body, status = view(*args, **kwargs)
            except Exception:
                logger.exception("%s: unexpected error", operation)
                return jsonify({"error": "Unexpected error"}), 500
            if status < 400:
                logger.info("%s successful", operation)
            else:
                logger.warning("%s failed: %s", operation, body.get_json()["error"])
            return body, status
        return wrapper
    return decorator


def check_birth(value):
    try:
        born = date.fromisoformat(value)
    except (TypeError, ValueError):
        return "Invalid date of birth"
    if born >= date.today():
        return "Date of birth must be in the past"
    return None


def check_photo(value):
    match = PHOTO_RE.match(str(value))
    if not match:
        return "Photo must be a PNG or JPEG image"
    try:
        raw = base64.b64decode(match.group(2), validate=True)
    except binascii.Error:
        return "Photo is corrupted"
    if len(raw) > MAX_PHOTO_BYTES:
        return "Photo exceeds 2 MB"
    return None


def check_email(value):
    return None if EMAIL_RE.match(str(value)) else "Invalid email address"


def check_name(value):
    return None if NAME_RE.match(str(value)) else "Invalid name"


def check_username(value):
    return None if USERNAME_RE.match(str(value)) else "Invalid username"


def check_password(value):
    strong = (len(str(value)) >= 8 and re.search(r"[A-Z]", value)
              and re.search(r"[a-z]", value) and re.search(r"\d", value))
    return None if strong else "Password is too weak"


CHECKS = {
    "email": check_email,
    "password": check_password,
    "date_birth": check_birth,
    "name": check_name,
    "username": check_username,
    "photo": check_photo,
}


def check_profile(data, fields):
    """Return the first diagnosis found for the given fields, or None."""
    for field in fields:
        if not data.get(field):
            return f"Missing field: {field}"
        error = CHECKS[field](data[field])
        if error:
            return error
    return None


def public_user(user):
    return {"id": str(user["_id"]), "name": user.get("name"),
            "username": user.get("username"), "email": user.get("email"),
            "date_birth": user.get("date_birth"), "photo": user.get("photo")}


def public_conversation(conversation):
    return {"id": str(conversation["_id"]), "title": conversation["title"],
            "created_at": conversation["created_at"].isoformat(),
            "updated_at": conversation["updated_at"].isoformat()}
