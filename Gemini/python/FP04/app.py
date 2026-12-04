import os
from datetime import datetime, time, timezone
from typing import Callable, Optional
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    default_provider_verifier,
    verify_external_token,
    parse_past_or_today_birth_date,
    validate_and_save_photo,
    generate_external_password_hash,
    generate_token,
    serialize_user,
)

app = Flask(__name__)
CORS(app)

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads/photos")
logger = get_logger("FP04_RegisterWithExternalApp")
db = get_db()
users_collection = db["users"]

provider_verifier: Callable[[str], Optional[dict]] = default_provider_verifier


def set_provider_verifier(verifier: Callable[[str], Optional[dict]]) -> None:
    global provider_verifier
    provider_verifier = verifier


def extract_registration_request() -> tuple[dict, Optional]:
    if request.content_type and "multipart/form-data" in request.content_type:
        payload = request.form.to_dict()
        photo_file = request.files.get("photo")
        return payload, photo_file

    payload = request.get_json(silent=True) or {}
    photo_file = request.files.get("photo") if request.files else None
    return payload, photo_file


def extract_external_token(data: dict) -> Optional[str]:
    if not isinstance(data, dict):
        return None
    token = data.get("external_token")
    if not isinstance(token, str) or not token.strip():
        return None
    return token.strip()


def validate_birth_date_value(data: dict) -> tuple[Optional[datetime], Optional[str]]:
    if not isinstance(data, dict):
        return None, "Missing or invalid birth date"

    raw_birth = data.get("date_birth")
    if raw_birth is None or (isinstance(raw_birth, str) and not raw_birth.strip()):
        return None, "Missing or invalid birth date"

    parsed_date = parse_past_or_today_birth_date(raw_birth)
    if parsed_date is None:
        return None, "Missing or invalid birth date"

    birth_dt = datetime.combine(parsed_date, time.min, tzinfo=timezone.utc)
    return birth_dt, None


@app.route("/auth/external/register", methods=["POST"])
def register_with_external_app():
    try:
        data, photo_file = extract_registration_request()

        external_token = extract_external_token(data)
        if not external_token:
            logger.warning("External registration failed: Refused external authentication (missing external_token)")
            return jsonify({"error": "Refused external authentication"}), 401

        identity = verify_external_token(external_token, provider_verifier)
        if not identity:
            logger.warning("External registration failed: Refused external authentication by provider verifier")
            return jsonify({"error": "Refused external authentication"}), 401

        birth_dt, birth_error = validate_birth_date_value(data)
        if birth_error:
            logger.warning(f"External registration failed: {birth_error}")
            return jsonify({"error": birth_error}), 400

        photo_path, photo_error = validate_and_save_photo(data, photo_file, UPLOAD_DIR)
        if photo_error:
            logger.warning(f"External registration failed: {photo_error}")
            return jsonify({"error": photo_error}), 400

        email = str(identity.get("email") or "").strip().lower()
        if not email:
            logger.warning("External registration failed: Refused external authentication (no email in identity)")
            return jsonify({"error": "Refused external authentication"}), 401

        if users_collection.find_one({"email": email}):
            logger.warning(f"External registration failed: Duplicate email '{email}'")
            return jsonify({"error": "Duplicate email"}), 409

        base_handle = email.split("@")[0]
        user_doc = {
            "name": str(identity.get("name") or base_handle).strip(),
            "username": str(identity.get("username") or base_handle).strip(),
            "email": email,
            "password": generate_external_password_hash(),
            "date_birth": birth_dt,
            "photo": photo_path,
        }

        insert_result = users_collection.insert_one(user_doc)
        if not insert_result.inserted_id:
            logger.error(f"External registration failed: Insert failure for email '{email}'")
            return jsonify({"error": "Insert failure"}), 500

        user_doc["_id"] = insert_result.inserted_id
        user_id = str(insert_result.inserted_id)
        token = generate_token(user_id)
        safe_user = serialize_user(user_doc)

        logger.info(f"External registration succeeded for user_id='{user_id}' (email='{email}')")
        return jsonify({
            "message": "External registration successful",
            "token": token,
            "user": safe_user,
        }), 201

    except Exception as exc:
        logger.exception(f"Unexpected error during external registration: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
