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
    log_success,
    log_failure,
    log_unexpected_error,
    validate_email,
    validate_password,
    validate_name,
    validate_username,
    validate_birth_date,
    validate_photo,
    hash_password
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

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


def get_registration_data():
    return request.form


def save_photo(photo):
    if not photo or not photo.filename:
        return None

    extension = (
        ".png" if photo.mimetype == "image/png"
        else ".jpg"
    )

    filename = secure_filename(
        f"{uuid.uuid4().hex}{extension}"
    )

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    photo.save(filepath)

    return f"/uploads/{filename}"


@app.route("/auth/register", methods=["POST"])
def register():

    email = None
    photo_path = None

    try:
        data = get_registration_data()

        # Retrieve fields
        name = data.get("name", "").strip()
        username = data.get("username", "").strip()
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")
        confirm_password = data.get("confirm_password", "")
        birth_date_value = data.get("date_birth", "")

        photo = request.files.get("photo")

        # Check missing fields
        required_fields = {
            "name": name,
            "username": username,
            "email": email,
            "password": password,
            "confirm_password": confirm_password,
            "date_birth": birth_date_value
        }

        for field, value in required_fields.items():
            if not value:
                log_failure(f"Missing {field}", email)
                return error_response(
                    f"{field} is required",
                    400
                )

        # Validate name
        if not validate_name(name):
            log_failure("Invalid name", email)
            return error_response("Invalid name", 400)

        # Validate username
        if not validate_username(username):
            log_failure("Invalid username", email)
            return error_response(
                "Username must contain 3 to 30 letters, numbers or underscores",
                400
            )

        # Validate email
        if not validate_email(email):
            log_failure("Invalid email", email)
            return error_response("Invalid email format", 400)

        # Check duplicate email
        if users_collection.find_one({"email": email}):
            log_failure("Duplicate email", email)
            return error_response(
                "Email already exists",
                409
            )

        # Validate password
        if not validate_password(password):
            log_failure("Weak password", email)
            return error_response(
                "Password must contain at least 8 characters, one uppercase letter, one lowercase letter and one digit",
                400
            )

        # Validate password confirmation
        if password != confirm_password:
            log_failure("Password confirmation mismatch", email)
            return error_response(
                "Passwords do not match",
                400
            )

        # Validate birth date
        birth_date = validate_birth_date(birth_date_value)

        if birth_date is None:
            log_failure("Invalid or future birth date", email)
            return error_response(
                "Invalid or future birth date",
                400
            )

        # Validate photo
        if not validate_photo(photo):
            log_failure("Invalid photo", email)
            return error_response(
                "Photo must be PNG or JPEG and not exceed 2 MB",
                400
            )

        # Hash password
        hashed_password = hash_password(password)

        # Save photo
        photo_path = save_photo(photo)

        user = {
            "name": name,
            "username": username,
            "email": email,
            "password": hashed_password,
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

        log_success(email)

        return success_response(
            "Registration successful",
            {
                "user": {
                    "id": str(result.inserted_id),
                    "name": name,
                    "username": username,
                    "email": email,
                    "date_birth": birth_date.isoformat(),
                    "photo": photo_path
                }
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
