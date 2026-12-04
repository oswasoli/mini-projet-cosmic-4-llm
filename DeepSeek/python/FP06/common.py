import logging
import re
from datetime import datetime
from functools import wraps
from bson import ObjectId
from flask import request, jsonify, g
import jwt
JWT_SECRET = "your-secret-key"
JWT_ALGORITHM = "HS256"
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("fp06")
def get_token_from_header():
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    return auth[len("Bearer "):].strip()
def decode_token(token):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None
def auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = get_token_from_header()
        if not token:
            logger.warning("Authentication required: missing token")
            return jsonify({"error": "Authentication required"}), 401
        payload = decode_token(token)
        if not payload or "user_id" not in payload:
            logger.warning("Authentication required: invalid token")
            return jsonify({"error": "Authentication required"}), 401
        try:
            g.user_id = ObjectId(payload["user_id"])
        except Exception:
            logger.warning("Authentication required: malformed user id in token")
            return jsonify({"error": "Authentication required"}), 401
        return fn(*args, **kwargs)
    return wrapper
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
def validate_registration_fields(data, require_password=True):
    """Returns (errors_dict, parsed_fields)."""
    errors = {}
    parsed = {}
    name = (data.get("name") or "").strip()
    if not name or len(name) > 100:
        errors["name"] = "Name is required (max 100 chars)"
    else:
        parsed["name"] = name
    username = (data.get("username") or "").strip()
    if not USERNAME_RE.match(username):
        errors["username"] = "Username must be 3-30 alphanumeric/underscore chars"
    else:
        parsed["username"] = username
    email = (data.get("email") or "").strip().lower()
    if not EMAIL_RE.match(email):
        errors["email"] = "A valid email is required"
    else:
        parsed["email"] = email
    password = data.get("password") or ""
    confirm = data.get("confirm_password") or ""
    if require_password:
        if len(password) < 8:
            errors["password"] = "Password must be at least 8 characters"
        elif password != confirm:
            errors["confirm_password"] = "Passwords do not match"
        else:
            parsed["password"] = password
    date_birth_raw = data.get("date_birth")
    if not date_birth_raw:
        errors["date_birth"] = "Date of birth is required"
    else:
        try:
            parsed["date_birth"] = datetime.fromisoformat(str(date_birth_raw))
        except ValueError:
            errors["date_birth"] = "Date of birth must be ISO format (YYYY-MM-DD)"
    photo = data.get("photo")
    if photo is not None and not isinstance(photo, str):
        errors["photo"] = "Photo must be a string"
    else:
        parsed["photo"] = photo or ""
    return errors, parsed
def log_success(action, user_id):
    logger.info("SUCCESS action=%s user_id=%s", action, user_id)
def log_failure(action, user_id, cause):
    logger.warning("FAILURE action=%s user_id=%s cause=%s", action, user_id, cause)
def log_unexpected(action, user_id, exc):
    logger.exception("UNEXPECTED action=%s user_id=%s error=%s", action, user_id, exc)
