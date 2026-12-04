from typing import Callable, Optional
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    default_provider_verifier,
    verify_external_token,
    generate_token,
    serialize_user,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP02_LoginWithExternalApp")
db = get_db()
users_collection = db["users"]

provider_verifier: Callable[[str], Optional[dict]] = default_provider_verifier


def set_provider_verifier(verifier: Callable[[str], Optional[dict]]) -> None:
    global provider_verifier
    provider_verifier = verifier


def extract_external_token(data: dict) -> Optional[str]:
    if not isinstance(data, dict):
        return None
    token = data.get("external_token")
    if not isinstance(token, str) or not token.strip():
        return None
    return token.strip()


def find_user_by_identity(identity: dict) -> Optional[dict]:
    if not isinstance(identity, dict):
        return None

    email = identity.get("email")
    if isinstance(email, str) and email.strip():
        user = users_collection.find_one({"email": email.strip().lower()})
        if user:
            return user

    external_id = identity.get("external_id") or identity.get("sub")
    if external_id:
        user = users_collection.find_one({"external_id": str(external_id)})
        if user:
            return user

    username = identity.get("username")
    if isinstance(username, str) and username.strip():
        return users_collection.find_one({"username": username.strip()})

    return None


@app.route("/auth/external/login", methods=["POST"])
def login_with_external_app():
    try:
        data = request.get_json(silent=True) or {}
        external_token = extract_external_token(data)

        if not external_token:
            logger.warning("External login failed: Refused external authentication (missing or invalid external_token)")
            return jsonify({"error": "Refused external authentication"}), 401

        identity = verify_external_token(external_token, provider_verifier)
        if not identity:
            logger.warning("External login failed: Refused external authentication by provider verifier")
            return jsonify({"error": "Refused external authentication"}), 401

        user = find_user_by_identity(identity)
        if not user:
            logger.warning(f"External login failed: User not found for identity={identity}")
            return jsonify({"error": "User not found"}), 404

        user_id = str(user["_id"])
        token = generate_token(user_id)
        safe_user = serialize_user(user)

        logger.info(f"External login succeeded for user_id='{user_id}'")
        return jsonify({
            "message": "External login successful",
            "token": token,
            "user": safe_user,
        }), 200

    except Exception as exc:
        logger.exception(f"Unexpected error during external login: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
