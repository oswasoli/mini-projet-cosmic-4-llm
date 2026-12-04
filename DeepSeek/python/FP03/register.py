import os
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from pymongo.errors import PyMongoError
from common import (
    users_col, hash_password, validate_name, validate_username,
    validate_email, validate_password, validate_birth_date,
    validate_photo, error_response, log_success, log_failure, log_error,
    )
register_bp = Blueprint("register", __name__)
PHOTO_DIR = os.getenv("PHOTO_DIR", "uploads/photos")
REQUIRED_FIELDS = ("name", "username", "email", "password",
    "confirm_password", "date_birth")
def _missing_fields(data) -> list[str]:
    return [f for f in REQUIRED_FIELDS if not data.get(f)]
def _validate_all(data, photo_file):
    """Return first validation error string or None."""
    checks = (
        ("name", validate_name(data.get("name"))),
        ("username", validate_username(data.get("username"))),
        ("email", validate_email(data.get("email"))),
        ("password", validate_password(data.get("password"))),
        ("date_birth", validate_birth_date(data.get("date_birth"))),
        ("photo", validate_photo(photo_file)),
        )
    for field, err in checks:
        if err:
            return field, err
    if data.get("password") != data.get("confirm_password"):
        return "confirm_password", "Password confirmation does not match."
    return None, None
def _save_photo(photo_file):
    if not photo_file:
        return None
    os.makedirs(PHOTO_DIR, exist_ok=True)
    fname = secure_filename(photo_file.filename) or "photo"
    path = os.path.join(PHOTO_DIR, fname)
    photo_file.save(path)
    return path
@register_bp.route("/auth/register", methods=["POST"])
def register():
    # Multipart because of the photo; fall back to JSON if no file.
    data = request.form.to_dict() if request.form else (request.get_json(silent=True) or {})
    photo_file = request.files.get("photo")
    try:
        missing = _missing_fields(data)
        if missing:
            log_failure("register", "missing_fields", {"missing": missing})
            return error_response(f"Missing field(s): {', '.join(missing)}.")
        field, err = _validate_all(data, photo_file)
        if err:
            log_failure("register", f"invalid_{field}", {"email": data.get("email")})
            return error_response(err)
        email = data["email"].strip().lower()
        username = data["username"].strip()
        if users_col.find_one({"email": email}):
            log_failure("register", "duplicate_email", {"email": email})
            return error_response("Email already registered.", 409)
        if users_col.find_one({"username": username}):
            log_failure("register", "duplicate_username", {"username": username})
            return error_response("Username already taken.", 409)
        photo_path = _save_photo(photo_file)
        user_doc = {
            "name": data["name"].strip(),
            "username": username,
            "email": email,
            "password": hash_password(data["password"]),
            "date_birth": datetime.strptime(data["date_birth"], "%Y-%m-%d"),
            "photo": photo_path,
            "created_at": datetime.utcnow(),
            }
        result = users_col.insert_one(user_doc)
        log_success("register", {"user_id": str(result.inserted_id), "email": email})
        return jsonify({
            "message": "Registration successful.",
            "email": email,
            "id": str(result.inserted_id),
            }), 201
    except PyMongoError as exc:
        log_error("register_db_insert", exc, {"email": data.get("email")})
        return error_response("Database insert failed. Please try again later.", 500)
    except Exception as exc:
        log_error("register_unexpected", exc)
        return error_response("Unexpected error. Please try again later.", 500)
