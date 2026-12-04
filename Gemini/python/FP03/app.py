import os
from datetime import datetime, time, timezone
from typing import Optional
from werkzeug.utils import secure_filename
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    MAX_PHOTO_SIZE_BYTES,
    ALLOWED_PHOTO_EXTENSIONS,
    ALLOWED_PHOTO_MIME_TYPES,
    get_db,
    get_logger,
    is_valid_email,
    is_valid_name,
    is_valid_username,
    is_strong_password,
    parse_past_or_today_birth_date,
    hash_password,
    generate_token,
    serialize_user,
)

app = Flask(__name__)
CORS(app)

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads/photos")
os.makedirs(UPLOAD_DIR, exist_ok=True)

logger = get_logger("FP03_RegisterWithEmail")
db = get_db()
users_collection = db["users"]


def extract_registration_input() -> tuple[dict, Optional]:
    if request.content_type and "multipart/form-data" in request.content_type:
        payload = request.form.to_dict()
        photo_file = request.files.get("photo")
        return payload, photo_file

    payload = request.get_json(silent=True) or {}
    photo_file = request.files.get("photo") if request.files else None
    return payload, photo_file


def validate_fields_and_credentials(data: dict) -> Optional[str]:
    required_fields = [
        ("name", "Missing name"),
        ("username", "Missing username"),
        ("email", "Missing email"),
        ("password", "Missing password"),
        ("confirm_password", "Missing confirm_password"),
        ("date_birth", "Missing date_birth"),
    ]
    for field_name, error_msg in required_fields:
        val = data.get(field_name)
        if val is None or (isinstance(val, str) and not val.strip()):
            return error_msg

    if not is_valid_name(str(data["name"])):
        return "Invalid name"

    if not is_valid_username(str(data["username"])):
        return "Invalid username"

    email = str(data["email"]).strip().lower()
    if not is_valid_email(email):
        return "Invalid email"

    password = str(data["password"])
    if not is_strong_password(password):
        return "Weak password"

    if password != str(data["confirm_password"]):
        return "Confirmation mismatch"

    if parse_past_or_today_birth_date(data["date_birth"]) is None:
        return "Invalid or future birth date"

    return None


def validate_and_save_photo(data: dict, photo_file) -> tuple[Optional[str], Optional[str]]:
    if photo_file is not None:
        filename = secure_filename(photo_file.filename or "")
        ext = os.path.splitext(filename)[1].lower()
        mime_type = (photo_file.mimetype or "").lower()

        if ext not in ALLOWED_PHOTO_EXTENSIONS and mime_type not in ALLOWED_PHOTO_MIME_TYPES:
            return None, "Photo must be PNG or JPEG"

        photo_file.seek(0, os.SEEK_END)
        size = photo_file.tell()
        photo_file.seek(0)
        if size == 0 or size > MAX_PHOTO_SIZE_BYTES:
            return None, "Photo must not exceed 2 MB"

        safe_ext = ext if ext in ALLOWED_PHOTO_EXTENSIONS else (
            ".png" if mime_type == "image/png" else ".jpg"
        )
        stored_name = f"{int(datetime.now(timezone.utc).timestamp() * 1000)}_{filename or 'photo'}{safe_ext}"
        if not stored_name.endswith(safe_ext):
            stored_name = f"{stored_name}{safe_ext}"
        dest_path = os.path.join(UPLOAD_DIR, stored_name)
        photo_file.save(dest_path)
        return dest_path, None

    photo_str = data.get("photo")
    if photo_str is None or (isinstance(photo_str, str) and not photo_str.strip()):
        return None, "Missing photo"

    photo_val = str(photo_str).strip()
    ext = os.path.splitext(photo_val.split("?")[0])[1].lower()
    if ext not in ALLOWED_PHOTO_EXTENSIONS and not photo_val.startswith("data:image/png") and not photo_val.startswith("data:image/jpeg"):
        return None, "Photo must be PNG or JPEG"

    if len(photo_val.encode("utf-8")) > MAX_PHOTO_SIZE_BYTES:
        return None, "Photo must not exceed 2 MB"

    return photo_val, None


@app.route("/auth/register", methods=["POST"])
def register_with_email():
    try:
        data, photo_file = extract_registration_input()

        validation_error = validate_fields_and_credentials(data)
        if validation_error:
            logger.warning(f"Registration failed: {validation_error}")
            return jsonify({"error": validation_error}), 400

        photo_path, photo_error = validate_and_save_photo(data, photo_file)
        if photo_error:
            logger.warning(f"Registration failed: {photo_error}")
            return jsonify({"error": photo_error}), 400

        email = str(data["email"]).strip().lower()
        existing_user = users_collection.find_one({"email": email})
        if existing_user:
            logger.warning(f"Registration failed: Duplicate email '{email}'")
            return jsonify({"error": "Duplicate email"}), 409

        birth_date_obj = parse_past_or_today_birth_date(data["date_birth"])
        birth_dt = datetime.combine(birth_date_obj, time.min, tzinfo=timezone.utc)

        user_doc = {
            "name": str(data["name"]).strip(),
            "username": str(data["username"]).strip(),
            "email": email,
            "password": hash_password(str(data["password"])),
            "date_birth": birth_dt,
            "photo": photo_path,
        }

        insert_result = users_collection.insert_one(user_doc)
        if not insert_result.inserted_id:
            logger.error(f"Registration failed: Database insert failure for email '{email}'")
            return jsonify({"error": "Database insert failure"}), 500

        user_doc["_id"] = insert_result.inserted_id
        user_id = str(insert_result.inserted_id)
        token = generate_token(user_id)
        safe_user = serialize_user(user_doc)

        logger.info(f"Registration succeeded for user_id='{user_id}' (email='{email}')")
        return jsonify({
            "message": "Registration successful",
            "token": token,
            "user": safe_user,
        }), 201

    except Exception as exc:
        logger.exception(f"Unexpected error during registration: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
