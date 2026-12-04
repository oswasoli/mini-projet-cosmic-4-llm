from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    is_valid_email,
    verify_password,
    generate_token,
    serialize_user,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP01_LoginWithEmail")
db = get_db()
users_collection = db["users"]


def validate_login_payload(data: dict) -> tuple[str | None, str | None, str | None]:
    if not isinstance(data, dict):
        return None, None, "Missing email"

    email = data.get("email")
    password = data.get("password")

    if not email or not str(email).strip():
        return None, None, "Missing email"

    if not password or not str(password).strip():
        return None, None, "Missing password"

    clean_email = str(email).strip().lower()
    if not is_valid_email(clean_email):
        return None, None, "Invalid email format"

    return clean_email, str(password), None


@app.route("/auth/login", methods=["POST"])
def login_with_email():
    try:
        data = request.get_json(silent=True) or {}
        email, password, validation_error = validate_login_payload(data)

        if validation_error:
            logger.warning(f"Login failed: {validation_error}")
            return jsonify({"error": validation_error}), 400

        user = users_collection.find_one({"email": email})
        if not user:
            logger.warning(f"Login failed: User not found for email '{email}'")
            return jsonify({"error": "User not found"}), 404

        if not verify_password(password, user.get("password", "")):
            logger.warning(f"Login failed: Incorrect password for email '{email}'")
            return jsonify({"error": "Incorrect password"}), 401

        user_id = str(user["_id"])
        token = generate_token(user_id)
        safe_user = serialize_user(user)

        logger.info(f"Login succeeded for user_id='{user_id}' (email='{email}')")
        return jsonify({
            "message": "Login successful",
            "token": token,
            "user": safe_user,
        }), 200

    except Exception as exc:
        logger.exception(f"Unexpected error during login: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
