import os
from datetime import datetime, time, timezone
from typing import Optional
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    parse_object_id,
    is_valid_email,
    is_valid_name,
    is_valid_username,
    is_strong_password,
    parse_past_or_today_birth_date,
    validate_and_save_photo,
    hash_password,
    serialize_user,
)

app = Flask(__name__)
CORS(app)

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads/photos")
logger = get_logger("FP06_EditAccount")
db = get_db()
users_collection = db["users"]


def extract_update_request() -> tuple[dict, Optional]:
    if request.content_type and "multipart/form-data" in request.content_type:
        payload = request.form.to_dict()
        photo_file = request.files.get("photo")
        return payload, photo_file

    payload = request.get_json(silent=True) or {}
    photo_file = request.files.get("photo") if request.files else None
    return payload, photo_file


def validate_update_fields(data: dict) -> Optional[str]:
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


@app.route("/account", methods=["PUT"])
def edit_account():
    try:
        user_id_str = decode_bearer_token(request.headers.get("Authorization"))
        if not user_id_str:
            logger.warning("Edit account failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        object_id = parse_object_id(user_id_str)
        if not object_id:
            logger.warning(f"Edit account failed: Account not found for token subject '{user_id_str}'")
            return jsonify({"error": "Account not found"}), 404

        existing_user = users_collection.find_one({"_id": object_id})
        if not existing_user:
            logger.warning(f"Edit account failed: Account not found for user_id='{user_id_str}'")
            return jsonify({"error": "Account not found"}), 404

        if str(existing_user["_id"]) != user_id_str:
            logger.warning(f"Edit account failed: Forbidden access attempt by '{user_id_str}'")
            return jsonify({"error": "Authentication required"}), 403

        data, photo_file = extract_update_request()

        validation_error = validate_update_fields(data)
        if validation_error:
            logger.warning(f"Edit account failed for user_id='{user_id_str}': {validation_error}")
            return jsonify({"error": validation_error}), 400

        photo_path, photo_error = validate_and_save_photo(data, photo_file, UPLOAD_DIR)
        if photo_error:
            logger.warning(f"Edit account failed for user_id='{user_id_str}': {photo_error}")
            return jsonify({"error": photo_error}), 400

        email = str(data["email"]).strip().lower()
        duplicate = users_collection.find_one({"email": email, "_id": {"$ne": object_id}})
        if duplicate:
            logger.warning(f"Edit account failed for user_id='{user_id_str}': Duplicate email '{email}'")
            return jsonify({"error": "Duplicate email"}), 409

        birth_date_obj = parse_past_or_today_birth_date(data["date_birth"])
        birth_dt = datetime.combine(birth_date_obj, time.min, tzinfo=timezone.utc)

        replacement_doc = {
            "name": str(data["name"]).strip(),
            "username": str(data["username"]).strip(),
            "email": email,
            "password": hash_password(str(data["password"])),
            "date_birth": birth_dt,
            "photo": photo_path,
        }

        replace_result = users_collection.replace_one({"_id": object_id}, replacement_doc)
        if not replace_result.acknowledged or replace_result.matched_count == 0:
            logger.error(f"Edit account failed: Database update failure for user_id='{user_id_str}'")
            return jsonify({"error": "Database update failure"}), 500

        updated_doc = {"_id": object_id, **replacement_doc}
        safe_user = serialize_user(updated_doc)

        logger.info(f"Edit account succeeded for user_id='{user_id_str}'")
        return jsonify({
            "message": "Account updated successfully",
            "user": safe_user,
        }), 200

    except Exception as exc:
        logger.exception(f"Unexpected error while editing account: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
