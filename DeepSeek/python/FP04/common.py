import os
import logging
from datetime import datetime
from functools import wraps
import jwt
from flask import request, jsonify
logger = logging.getLogger("fp04")
logger.setLevel(logging.INFO)
SECRET = os.getenv("JWT_SECRET", "change-me")
ALGORITHM = "HS256"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
MAX_PHOTO_BYTES = 2 * 1024 * 1024
def init_logging():
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
            )
        logger.addHandler(handler)
def verify_external_token(token):
    """Decode/validate an external provider token. Returns payload or None."""
    if not token:
        return None
    try:
        return jwt.decode(token, SECRET, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
def parse_birth_date(value):
    """Return a datetime.date or None if missing/invalid."""
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
def is_valid_extension(filename):
    if not filename or "." not in filename:
        return False
    return filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
def is_valid_photo_size(content):
    return content is not None and 0 < len(content) <= MAX_PHOTO_BYTES
def save_photo(file_storage, upload_dir):
    """Persist the uploaded photo and return its relative path."""
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = os.path.basename(file_storage.filename)
    path = os.path.join(upload_dir, safe_name)
    file_storage.save(path)
    return safe_name
def message(text, error=False, status=200):
    key = "error" if error else "message"
    return jsonify({key: text}), status
def require_json(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not request.is_json:
            return message("Request body must be JSON.", error=True, status=400)
        return fn(*args, **kwargs)
    return wrapper
