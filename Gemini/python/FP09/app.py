from datetime import datetime, timezone
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    validate_conversation_title,
    serialize_conversation,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP09_CreateConversations")
db = get_db()
conversations_collection = db["conversations"]


def get_authenticated_user_id() -> str | None:
    return decode_bearer_token(request.headers.get("Authorization"))


@app.route("/conversations", methods=["POST"])
def create_conversation():
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            logger.warning("Create conversation failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        data = request.get_json(silent=True) or {}
        clean_title = validate_conversation_title(data.get("title"))
        if not clean_title:
            logger.warning(f"Create conversation failed for user_id='{user_id}': Invalid title")
            return jsonify({"error": "Invalid title"}), 400

        now = datetime.now(timezone.utc)
        conv_doc = {
            "user_id": user_id,
            "title": clean_title,
            "created_at": now,
            "updated_at": now,
            "mapping": {},
        }

        insert_result = conversations_collection.insert_one(conv_doc)
        if not insert_result.inserted_id:
            logger.error(f"Create conversation failed for user_id='{user_id}': Creation failure")
            return jsonify({"error": "Creation failure"}), 500

        conv_doc["_id"] = insert_result.inserted_id
        serialized = serialize_conversation(conv_doc)

        logger.info(
            f"Create conversation succeeded for user_id='{user_id}' (conversation_id='{serialized['id']}')"
        )
        return jsonify({
            "message": "Conversation created successfully",
            "conversation": serialized,
        }), 201

    except Exception as exc:
        logger.exception(f"Unexpected error while creating conversation: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
