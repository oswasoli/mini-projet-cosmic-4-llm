from flask import Flask, request, jsonify

from common import (
    get_users_collection,
    validate_login_payload,
    verify_password,
    generate_token,
    serialize_user,
    log_success,
    log_failure,
    log_error,
)

app = Flask(__name__)


@app.route("/auth/login", methods=["POST"])
def login():
    try:
        data = request.get_json(silent=True)

        error, cause = validate_login_payload(data)
        if error:
            log_failure("Login rejected", cause, email=(data or {}).get("email"))
            return jsonify({"message": error}), 400

        email = data["email"].strip().lower()
        password = data["password"]

        users = get_users_collection()
        user = users.find_one({"email": email})

        if user is None:
            log_failure("Login rejected", "user_not_found", email=email)
            return jsonify({"message": "User not found."}), 404

        if not verify_password(password, user.get("password", "")):
            log_failure("Login rejected", "incorrect_password", email=email)
            return jsonify({"message": "Incorrect password."}), 401

        token = generate_token(user["_id"])
        public_user = serialize_user(user)
        log_success("Login successful", user_id=public_user["id"], email=email)
        return jsonify({"token": token, "user": public_user}), 200

    except Exception as exc:  # noqa: BLE001
        log_error("Login unexpected error", error=str(exc))
        return jsonify({"message": "An unexpected error occurred."}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
