import os
import uuid

from flask import Flask, request
from flask_pymongo import PyMongo
from flask_cors import CORS
from pymongo.errors import PyMongoError
from werkzeug.utils import secure_filename

from common import (
    error_response,
    success_response,
    require_authentication,
    validate_email,
    validate_name,
    validate_username,
    validate_password,
    validate_birth_date,
    validate_photo,
    hash_password,
    serialize_user,
    log_success,
    log_failure,
    log_unexpected_error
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


# -------------------------
# Photo management
# -------------------------

def save_photo(photo):

    if not photo or not photo.filename:
        return None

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


# -------------------------
# Account update
# -------------------------

@app.route("/account", methods=["PUT"])
@require_authentication
def edit_account(user_id):

    photo_path = None

    try:

        # Find authenticated user's account
        existing_user = users_collection.find_one({
            "_id": user_id
        })

        if not existing_user:

            log_failure("Account not found", user_id)

            return error_response(
                "Account not found",
                404
            )

        # Retrieve form fields
        data = request.form

        name = data.get("name", "").strip()
        username = data.get("username", "").strip()
        email = data.get("email", "").strip().lower()

        password = data.get("password", "")
        confirm_password = data.get("confirm_password", "")

        birth_date_value = data.get("date_birth", "")

        photo = request.files.get("photo")

        # Validate required fields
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

                log_failure(
                    f"Missing {field}",
                    user_id
                )

                return error_response(
                    f"{field} is required",
                    400
                )

        # Validate name
        if not validate_name(name):

            log_failure("Invalid name", user_id)

            return error_response(
                "Invalid name",
                400
            )

        # Validate username
        if not validate_username(username):

            log_failure("Invalid username", user_id)

            return error_response(
                "Username must contain 3 to 30 letters, numbers or underscores",
                400
            )

        # Validate email
        if not validate_email(email):

            log_failure("Invalid email format", user_id)

            return error_response(
                "Invalid email format",
                400
            )

        # Check duplicate email excluding current user
        duplicate_user = users_collection.find_one({
            "email": email,
            "_id": {"$ne": user_id}
        })

        if duplicate_user:

            log_failure("Duplicate email", user_id)

            return error_response(
                "Email already exists",
                409
            )

        # Validate password
        if not validate_password(password):

            log_failure("Weak password", user_id)

            return error_response(
                "Password must contain at least 8 characters, one uppercase letter, one lowercase letter and one digit",
                400
            )

        # Validate password confirmation
        if password != confirm_password:

            log_failure(
                "Password confirmation mismatch",
                user_id
            )

            return error_response(
                "Passwords do not match",
                400
            )

        # Validate birth date
        birth_date = validate_birth_date(
            birth_date_value
        )

        if birth_date is None:

            log_failure("Invalid birth date", user_id)

            return error_response(
                "Invalid or future birth date",
                400
            )

        # Validate uploaded photo if provided
        if not validate_photo(photo):

            log_failure("Invalid photo", user_id)

            return error_response(
                "Photo must be PNG or JPEG and not exceed 2 MB",
                400
            )

        # Preserve existing photo if no new photo is uploaded
        if photo and photo.filename:

            photo_path = save_photo(photo)

        else:

            photo_path = existing_user.get("photo")

        # Prepare replacement fields
        updated_user = {
            "name": name,
            "username": username,
            "email": email,
            "password": hash_password(password),
            "date_birth": birth_date,
            "photo": photo_path
        }

        # Replace account fields
        result = users_collection.update_one(
            {"_id": user_id},
            {"$set": updated_user}
        )

        if result.matched_count == 0:

            log_failure("Account not found", user_id)

            return error_response(
                "Account not found",
                404
            )

        if result.modified_count == 0:

            # Check that the account still exists.
            # An unchanged document is not an update failure.
            current_user = users_collection.find_one({
                "_id": user_id
            })

            if not current_user:

                log_failure("Account not found", user_id)

                return error_response(
                    "Account not found",
                    404
                )

        # Retrieve updated account
        user = users_collection.find_one({
            "_id": user_id
        })

        log_success(user_id)

        return success_response(
            "Account updated successfully",
            {
                "user": serialize_user(user)
            }
        )

    except PyMongoError:

        log_failure(
            "Database update failure",
            user_id
        )

        return error_response(
            "Database update failed",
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
