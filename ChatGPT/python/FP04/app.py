import os
import uuid

from flask import Flask, request
from flask_pymongo import PyMongo
from flask_cors import CORS
from werkzeug.utils import secure_filename
from pymongo.errors import PyMongoError

from common import (
    error_response,
    success_response,
    generate_token,
    validate_birth_date,
    validate_photo,
    log_success,
    log_failure,
    log_unexpected_error,
    serialize_user
)


app = Flask(__name__)

CORS(app)

app.config["MONGO_URI"] = os.environ.get(
    "MONGO_URI",
    "mongodb://localhost:27017/llm_database"
)

app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024

mongo = PyMongo(app)

users_collection = mongo.db.users

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# External provider token verifier.
# Replace with the real provider SDK/API verification.
def verify_external_token(external_token):
    raise NotImplementedError(
        "Configure the external provider token verifier"
    )


def save_photo(photo):
    extension = os.path.splitext(photo.filename)[1].lower()

    filename = secure_filename(
        f"{uuid.uuid4().hex}{extension}"
    )

    filepath = os.path.join(
        UPLOAD_FOLDER,
        filename
    )

    photo.save(filepath)

    return f"/uploads/{filename}"


@app.route("/auth/external/register", methods=["POST"])
def external_register():

    email = None

    try:
        external_token = request.form.get("external_token")

        birth_date_value = request.form.get("date_birth")

        photo = request.files.get("photo")

        # Validate external token presence
        if not external_token:
            log_failure("Missing external token")
            return error_response(
                "External token is required",
                400
            )

        # Verify external authentication
        try:
            provider_user = verify_external_token(external_token)

        except Exception:
            log_failure("External authentication refused")
            return error_response(
                "External authentication refused",
                401
            )

        if not provider_user or not provider_user.get("email"):
            log_failure("External authentication refused")
            return error_response(
                "External authentication refused",
                401
            )

        email = provider_user["email"].strip().lower()

        # Validate birth date
        if not birth_date_value:
            log_failure("Missing birth date", email)
            return error_response(
                "Birth date is required",
                400
            )

        birth_date = validate_birth_date(birth_date_value)

        if birth_date is None:
            log_failure("Invalid birth date", email)
            return error_response(
                "Invalid or future birth date",
                400
            )

        # Validate photo presence
        if not photo or not photo.filename:
            log_failure("Missing photo", email)
            return error_response(
                "Profile photo is required",
                400
            )

        # Validate photo format and size
        if not validate_photo(photo):
            log_failure("Wrong photo size or extension", email)
            return error_response(
                "Photo must be PNG or JPEG and not exceed 2 MB",
                400
            )

        # Check duplicate email
        if users_collection.find_one({"email": email}):
            log_failure("Duplicate email", email)
            return error_response(
                "Email already exists",
                409
            )

        # Get information from provider
        name = provider_user.get("name", "")
        username = provider_user.get(
            "username",
            email.split("@")[0]
        )

        # Save profile photo
        photo_path = save_photo(photo)

        user = {
            "name": name,
            "username": username,
            "email": email,
            "password": None,
            "date_birth": birth_date,
            "photo": photo_path
        }

        # Insert user into MongoDB
        result = users_collection.insert_one(user)

        if not result.inserted_id:
            log_failure("Database insert failure", email)
            return error_response(
                "Unable to create account",
                500
            )

        # Generate application JWT
        token = generate_token(result.inserted_id)

        user_data = serialize_user(
            user,
            result.inserted_id
        )

        log_success(email)

        return success_response(
            "External registration successful",
            {
                "token": token,
                "user": user_data
            }
        )

    except PyMongoError:
        log_failure("Database insert failure", email)
        return error_response(
            "Database operation failed",
            500
        )

    except Exception:
        log_unexpected_error()
        return error_response(
            "Internal server error",
            500
        )


if __name__ == "__main__":
    app.run(
        debug=True,
        port=5000
    )
