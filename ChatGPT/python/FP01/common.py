import logging
import os
import re
from functools import wraps

import jwt
from flask import jsonify, request
from bson import ObjectId


JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = "HS256"


def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )
    return logging.getLogger("fp01_login")


logger = configure_logging()


def validate_email(email):
    if not email:
        return False

    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return re.match(pattern, email) is not None


def generate_token(user):
    payload = {
        "user_id": str(user["_id"])
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )


def token_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization")

        if not auth_header or not auth_header.startswith("Bearer "):
            logger.warning("Authentication failed: missing token")
            return jsonify({"error": "Authentication required"}), 401

        token = auth_header.split(" ", 1)[1]

        try:
            payload = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=[JWT_ALGORITHM]
            )

            request.user_id = ObjectId(payload["user_id"])

        except (jwt.InvalidTokenError, KeyError, ValueError):
            logger.warning("Authentication failed: invalid token")
            return jsonify({"error": "Invalid or expired token"}), 401

        return func(*args, **kwargs)

    return wrapper


def handle_error(message, status_code):
    logger.error("Login failed: %s", message)
    return jsonify({"error": message}), status_code


def serialize_user(user):
    return {
        "id": str(user["_id"]),
        "name": user.get("name"),
        "username": user.get("username"),
        "email": user.get("email"),
        "date_birth": (
            user["date_birth"].isoformat()
            if user.get("date_birth")
            else None
        ),
        "photo": user.get("photo")
    }
