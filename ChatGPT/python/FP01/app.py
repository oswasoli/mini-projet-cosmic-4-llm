import os
import logging

from flask import Flask, request, jsonify
from flask_pymongo import PyMongo
from werkzeug.security import check_password_hash
from pymongo.errors import PyMongoError

from common import (
    logger,
    validate_email,
    generate_token,
    serialize_user,
    handle_error
)


app = Flask(__name__)

app.config["MONGO_URI"] = os.environ.get(
    "MONGO_URI",
    "mongodb://localhost:27017/my_database"
)

mongo = PyMongo(app)


@app.route("/auth/login", methods=["POST"])
def login():
    try:
        data = request.get_json(silent=True) or {}

        email = data.get("email", "").strip()
        password = data.get("password", "")

        # Validate required fields
        if not email:
            return handle_error("Email is required", 400)

        if not password:
            return handle_error("Password is required", 400)

        # Validate email format
        if not validate_email(email):
            return handle_error("Invalid email format", 400)

        # Find user
        user = mongo.db.users.find_one({
            "email": email
        })

        if not user:
            return handle_error("User not found", 404)

        # Verify password
        stored_password = user.get("password", "")

        try:
            password_valid = check_password_hash(
                stored_password,
                password
            )
        except (ValueError, TypeError):
            password_valid = False

        if not password_valid:
            return handle_error("Incorrect password", 401)

        # Generate authentication token
        token = generate_token(user)

        # Remove password from response
        user_data = serialize_user(user)

        logger.info(
            "Login successful for user: %s",
            user.get("email")
        )

        return jsonify({
            "message": "Login successful",
            "token": token,
            "user": user_data
        }), 200

    except PyMongoError:
        logger.exception("Database error during login")
        return jsonify({
            "error": "Database error"
        }), 500

    except Exception:
        logger.exception("Unexpected error during login")
        return jsonify({
            "error": "An unexpected error occurred"
        }), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
