from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    parse_object_id,
    serialize_user,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP05_ViewAccountDetails")
db = get_db()
users_collection = db["users"]


def get_authenticated_user_id() -> str | None:
    auth_header = request.headers.get("Authorization")
    return decode_bearer_token(auth_header)


@app.route("/account", methods=["GET"])
def view_account_details():
    try:
        user_id_str = get_authenticated_user_id()
        if not user_id_str:
            logger.warning("View account failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        object_id = parse_object_id(user_id_str)
        if not object_id:
            logger.warning(f"View account failed: Invalid subject id '{user_id_str}'")
            return jsonify({"error": "Account not found"}), 404

        user = users_collection.find_one({"_id": object_id})
        if not user:
            logger.warning(f"View account failed: Account not found for user_id='{user_id_str}'")
            return jsonify({"error": "Account not found"}), 404

        if str(user["_id"]) != user_id_str:
            logger.warning(f"View account failed: Forbidden access attempt by '{user_id_str}'")
            return jsonify({"error": "Authentication required"}), 403

        safe_user = serialize_user(user)
        logger.info(f"View account succeeded for user_id='{user_id_str}'")
        return jsonify({
            "message": "Account details retrieved successfully",
            "user": safe_user,
        }), 200

    except Exception as exc:
        logger.exception(f"Unexpected error while viewing account details: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
