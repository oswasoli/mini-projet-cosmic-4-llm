import os
import re
import logging
from datetime import datetime
from functools import wraps

import jwt
from flask import request, jsonify
from pymongo import MongoClient

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "app_db")
JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = int(os.environ.get("JWT_EXPIRATION_HOURS", "24"))

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("app")


def log_success(message, **extra):
    logger.info("SUCCESS: %s | %s", message, extra)


def log_failure(message, cause, **extra):
    logger.warning("FAILURE: %s | cause=%s | %s", message, cause, extra)


def log_error(message, **extra):
    logger.error("UNEXPECTED ERROR: %s | %s", message, extra, exc_info=True)


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
_client = None


def get_db():
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI)
    return _client[DB_NAME]


def get_users_collection():
    return get_db()["users"]


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def is_valid_email(email):
    return isinstance(email, str) and EMAIL_REGEX.match(email) is not None


def validate_login_payload(data):
    """Return (error_message, cause) or (None, None) if valid."""
    if not isinstance(data, dict):
        return "Invalid request body.", "invalid_body"

    email = data.get("email")
    password = data.get("password")

    if email is None or (isinstance(email, str) and email.strip() == ""):
        return "Email is required.", "missing_email"
    if password is None or (isinstance(password, str) and password == ""):
        return "Password is required.", "missing_password"
    if not is_valid_email(email):
        return "Invalid email format.", "invalid_email_format"
    return None, None


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------
import hashlib


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password, password_hash):
    return hash_password(password) == password_hash


# ---------------------------------------------------------------------------
# Auth / tokens
# ---------------------------------------------------------------------------
def generate_token(user_id):
    payload = {
        "sub": str(user_id),
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + __import__("datetime").timedelta(
            hours=JWT_EXPIRATION_HOURS
        ),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid Authorization header."}), 401
        token = auth_header.split(" ", 1)[1]
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token."}), 401
        request.user_id = payload.get("sub")
        return f(*args, **kwargs)

    return decorated


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------
def serialize_user(user):
    """Return a public user dict (no password)."""
    return {
        "id": str(user.get("_id")),
        "name": user.get("name"),
        "username": user.get("username"),
        "email": user.get("email"),
        "date_birth": user.get("date_birth").isoformat()
        if isinstance(user.get("date_birth"), datetime)
        else user.get("date_birth"),
        "photo": user.get("photo"),
    }
