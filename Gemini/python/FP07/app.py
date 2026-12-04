from typing import Optional
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    parse_object_id,
    verify_password,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP07_DeleteAccount")
db = get_db()
users_collection = db["users"]


def extract_password(data: dict) -> Optional[str]:
    if not isinstance(data, dict):
        return None
    password = data.get("password")
    if not isinstance(password, str) or not password:
        return None
    return password


@app.route("/account", methods=["DELETE"])
def delete_account():
    try:
        user_id_str = decode_bearer_token(request.headers.get("Authorization"))
        if not user_id_str:
            logger.warning("Delete account failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        object_id = parse_object_id(user_id_str)
        if not object_id:
            logger.warning(f"Delete account failed: Account not found for token subject '{user_id_str}'")
            return jsonify({"error": "Account not found"}), 404

        user = users_collection.find_one({"_id": object_id})
        if not user:
            logger.warning(f"Delete account failed: Account not found for user_id='{user_id_str}'")
            return jsonify({"error": "Account not found"}), 404

        if str(user["_id"]) != user_id_str:
            logger.warning(f"Delete account failed: Forbidden access attempt by '{user_id_str}'")
            return jsonify({"error": "Authentication required"}), 403

        data = request.get_json(silent=True) or {}
        password = extract_password(data)
        if not password or not verify_password(password, user.get("password", "")):
            logger.warning(f"Delete account failed: Incorrect password for user_id='{user_id_str}'")
            return jsonify({"error": "Incorrect password"}), 401

        delete_result = users_collection.delete_one({"_id": object_id})
        if not delete_result.acknowledged or delete_result.deleted_count == 0:
            logger.error(f"Delete account failed: Database delete failure for user_id='{user_id_str}'")
            return jsonify({"error": "Database delete failure"}), 500

        logger.info(f"Delete account succeeded for user_id='{user_id_str}'")
        return jsonify({
            "message": "Account deleted successfully",
        }), 200

    except Exception as exc:
        logger.exception(f"Unexpected error while deleting account: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
