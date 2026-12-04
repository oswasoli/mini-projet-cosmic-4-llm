from datetime import datetime, timezone
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    parse_object_id,
    validate_conversation_title,
    serialize_conversation,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP10_RenameConversations")
db = get_db()
conversations_collection = db["conversations"]


def get_authenticated_user_id() -> str | None:
    return decode_bearer_token(request.headers.get("Authorization"))


def find_user_conversation(conv_id: str, user_id: str) -> tuple[dict | None, str | None]:
    object_id = parse_object_id(conv_id)
    if object_id:
        doc = conversations_collection.find_one({"_id": object_id})
    else:
        doc = conversations_collection.find_one({"id": conv_id})

    if not doc:
        return None, "Conversation not found"

    if str(doc.get("user_id", "")) != user_id:
        return None, "Conversation not found"

    return doc, None


@app.route("/conversations/<conversation_id>", methods=["PATCH"])
def rename_conversation(conversation_id: str):
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            logger.warning("Rename conversation failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        data = request.get_json(silent=True) or {}
        clean_title = validate_conversation_title(data.get("title"))
        if not clean_title:
            logger.warning(
                f"Rename conversation failed for user_id='{user_id}', conversation_id='{conversation_id}': Invalid title"
            )
            return jsonify({"error": "Invalid title"}), 400

        existing_conv, lookup_error = find_user_conversation(conversation_id, user_id)
        if lookup_error or not existing_conv:
            logger.warning(
                f"Rename conversation failed for user_id='{user_id}', conversation_id='{conversation_id}': Conversation not found"
            )
            return jsonify({"error": "Conversation not found"}), 404

        now = datetime.now(timezone.utc)
        update_result = conversations_collection.update_one(
            {"_id": existing_conv["_id"], "user_id": user_id},
            {"$set": {"title": clean_title, "updated_at": now}},
        )
        if not update_result.acknowledged or update_result.matched_count == 0:
            logger.error(
                f"Rename conversation failed for user_id='{user_id}', conversation_id='{conversation_id}': Update failure"
            )
            return jsonify({"error": "Update failure"}), 500

        updated_doc = conversations_collection.find_one({"_id": existing_conv["_id"]}) or {
            **existing_conv,
            "title": clean_title,
            "updated_at": now,
        }
        serialized = serialize_conversation(updated_doc)

        logger.info(
            f"Rename conversation succeeded for user_id='{user_id}', conversation_id='{serialized['id']}'"
        )
        return jsonify({
            "message": "Conversation renamed successfully",
            "conversation": serialized,
        }), 200

    except Exception as exc:
        logger.exception(f"Unexpected error while renaming conversation: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
