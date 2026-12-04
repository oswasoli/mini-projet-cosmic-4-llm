import os
import re
import logging
from datetime import datetime
from functools import wraps
from flask import request, jsonify
from pymongo import MongoClient
from werkzeug.security import generate_password_hash
# ---------- Logging ----------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
logger = logging.getLogger("fp03")
def log_success(action: str, meta: dict = None):
    logger.info("SUCCESS %s | %s", action, meta or {})
def log_failure(action: str, cause: str, meta: dict = None):
    logger.warning("FAILURE %s | cause=%s | %s", action, cause, meta or {})
def log_error(action: str, exc: Exception, meta: dict = None):
    logger.exception("ERROR %s | %s | %s", action, meta or {}, exc)
# ---------- DB ----------
_client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
_db = _client[os.getenv("MONGO_DB", "fp03_db")]
users_col = _db["users"]
# ---------- Validation helpers ----------
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")
NAME_RE = re.compile(r"^[A-Za-zÀ-ÿ' -]{2,60}$")
PWD_UPPER = re.compile(r"[A-Z]")
PWD_LOWER = re.compile(r"[a-z]")
PWD_DIGIT = re.compile(r"\d")
ALLOWED_PHOTO = {"image/png", "image/jpeg"}
MAX_PHOTO_BYTES = 2 * 1024 * 1024
def validate_name(v) -> str | None:
    if not v or not isinstance(v, str) or not NAME_RE.match(v.strip()):
        return "Invalid name (2-60 letters, spaces, hyphens or apostrophes)."
    return None
def validate_username(v) -> str | None:
    if not v or not isinstance(v, str) or not USERNAME_RE.match(v):
        return "Invalid username (3-30 alphanumerics or underscores)."
    return None
def validate_email(v) -> str | None:
    if not v or not isinstance(v, str) or not EMAIL_RE.match(v.strip()):
        return "Invalid email address."
    return None
def validate_password(v) -> str | None:
    if not v or not isinstance(v, str) or len(v) < 8:
        return "Password must be at least 8 characters."
    if not PWD_UPPER.search(v):
        return "Password must contain an uppercase letter."
    if not PWD_LOWER.search(v):
        return "Password must contain a lowercase letter."
    if not PWD_DIGIT.search(v):
        return "Password must contain a digit."
    return None
def validate_birth_date(v) -> str | None:
    if not v:
        return "Date of birth is required."
    try:
        d = datetime.strptime(v, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return "Invalid date of birth (expected YYYY-MM-DD)."
    if d > datetime.utcnow().date():
        return "Date of birth cannot be in the future."
    if d.year < 1900:
        return "Date of birth is not valid."
    return None
def validate_photo(file) -> str | None:
    if file is None:
        return None # optional
    if file.mimetype not in ALLOWED_PHOTO:
        return "Photo must be PNG or JPEG."
    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(0)
    if size > MAX_PHOTO_BYTES:
        return "Photo must be 2 MB or smaller."
    return None
# ---------- Auth helpers ----------
def hash_password(pwd: str) -> str:
    return generate_password_hash(pwd)
def error_response(message: str, status: int = 400):
    return jsonify({"error": message}), status
def require_json(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not request.is_json:
            return error_response("Content-Type must be application/json.", 415)
        return fn(*args, **kwargs)
    return wrapper
