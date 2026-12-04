from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    parse_object_id,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP11_DeleteConversation")
db = get_db()
conversations_collection = db["conversations"]


def get_authenticated_user_id() -> str | None:
    return decode_bearer_token(request.headers.get("Authorization"))


def find_user_conversation(conv_id: str, user_id: str) -> dict | None:
    object_id = parse_object_id(conv_id)
    if object_id:
        doc = conversations_collection.find_one({"_id": object_id})
    else:
        doc = conversations_collection.find_one({"id": conv_id})

    if not doc:
        return None

    if str(doc.get("user_id", "")) != user_id:
        return None

    return doc


@app.route("/conversations/<conversation_id>", methods=["DELETE"])
def delete_conversation(conversation_id: str):
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            logger.warning("Delete conversation failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        existing_conv = find_user_conversation(conversation_id, user_id)
        if not existing_conv:
            logger.warning(
                f"Delete conversation failed for user_id='{user_id}', conversation_id='{conversation_id}': Conversation not found"
            )
            return jsonify({"error": "Conversation not found"}), 404

        delete_result = conversations_collection.delete_one(
            {"_id": existing_conv["_id"], "user_id": user_id}
        )
        if not delete_result.acknowledged or delete_result.deleted_count == 0:
            logger.error(
                f"Delete conversation failed for user_id='{user_id}', conversation_id='{conversation_id}': Delete failure"
            )
            return jsonify({"error": "Delete failure"}), 500

        logger.info(
            f"Delete conversation succeeded for user_id='{user_id}', conversation_id='{conversation_id}'"
        )
        return jsonify({
            "message": "Conversation deleted successfully",
        }), 200

    except Exception as exc:
        logger.exception(f"Unexpected error while deleting conversation: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
