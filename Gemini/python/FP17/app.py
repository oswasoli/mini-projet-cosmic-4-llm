from datetime import datetime, timezone
from typing import Optional
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    parse_object_id,
    validate_rating,
    serialize_feedback,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP17_AddFeedbackToResponse")
db = get_db()
conversations_collection = db["conversations"]
feedbacks_collection = db["message_feedbacks"]


def get_authenticated_user_id() -> Optional[str]:
    return decode_bearer_token(request.headers.get("Authorization"))


def find_user_conversation(conv_id: str, user_id: str) -> Optional[dict]:
    if not conv_id or not isinstance(conv_id, str):
        return None
    object_id = parse_object_id(conv_id)
    if object_id:
        doc = conversations_collection.find_one({"_id": object_id})
    else:
        doc = conversations_collection.find_one({"id": conv_id.strip()})

    if not doc:
        return None
    if str(doc.get("user_id", "")) != user_id:
        return None
    return doc


def message_exists_in_conversation(conv_doc: dict, target_message_id: str) -> bool:
    if not target_message_id or not isinstance(target_message_id, str):
        return False
    clean_msg_id = target_message_id.strip()
    mapping = conv_doc.get("mapping")
    if not isinstance(mapping, dict):
        return False

    for node_id, node in mapping.items():
        if not isinstance(node, dict):
            continue
        if str(node_id) == clean_msg_id:
            return True
        msg = node.get("message")
        if isinstance(msg, dict) and str(msg.get("id", "")) == clean_msg_id:
            return True

    return False


@app.route("/conversations/<conversation_id>/messages/<message_id>/feedback", methods=["POST"])
def add_feedback_to_response(conversation_id: str, message_id: str):
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            logger.warning("Add feedback failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        conv_doc = find_user_conversation(conversation_id, user_id)
        if not conv_doc:
            logger.warning(
                f"Add feedback failed for user_id='{user_id}', conversation_id='{conversation_id}': Conversation not found"
            )
            return jsonify({"error": "Conversation not found"}), 404

        if not message_exists_in_conversation(conv_doc, message_id):
            logger.warning(
                f"Add feedback failed for user_id='{user_id}', conversation_id='{conversation_id}', message_id='{message_id}': Message not found"
            )
            return jsonify({"error": "Message not found"}), 404

        data = request.get_json(silent=True) or {}
        clean_rating = validate_rating(data.get("rating"))
        if not clean_rating:
            logger.warning(
                f"Add feedback failed for user_id='{user_id}', conversation_id='{conversation_id}', message_id='{message_id}': Invalid rating"
            )
            return jsonify({"error": "Invalid rating"}), 400

        resolved_conv_id = str(conv_doc.get("_id", conv_doc.get("id", conversation_id)))
        now = datetime.now(timezone.utc)

        existing = feedbacks_collection.find_one({
            "user_id": user_id,
            "conversation_id": resolved_conv_id,
            "message_id": message_id,
        })

        if existing:
            update_result = feedbacks_collection.update_one(
                {"_id": existing["_id"], "user_id": user_id},
                {"$set": {"rating": clean_rating, "updated_at": now}},
            )
            if not update_result.acknowledged or update_result.matched_count == 0:
                logger.error(
                    f"Add feedback failed for user_id='{user_id}', conversation_id='{resolved_conv_id}', message_id='{message_id}': Save failure"
                )
                return jsonify({"error": "Save failure"}), 500
            saved_doc = feedbacks_collection.find_one({"_id": existing["_id"]}) or {
                **existing,
                "rating": clean_rating,
                "updated_at": now,
            }
        else:
            feedback_doc = {
                "user_id": user_id,
                "conversation_id": resolved_conv_id,
                "message_id": message_id,
                "rating": clean_rating,
                "created_at": now,
                "updated_at": now,
            }
            insert_result = feedbacks_collection.insert_one(feedback_doc)
            if not insert_result.inserted_id:
                logger.error(
                    f"Add feedback failed for user_id='{user_id}', conversation_id='{resolved_conv_id}', message_id='{message_id}': Save failure"
                )
                return jsonify({"error": "Save failure"}), 500
            saved_doc = {**feedback_doc, "_id": insert_result.inserted_id}

        serialized = serialize_feedback(saved_doc)
        logger.info(
            f"Add feedback succeeded for user_id='{user_id}', conversation_id='{resolved_conv_id}', message_id='{message_id}', rating='{clean_rating}'"
        )
        return jsonify({
            "message": "Feedback saved successfully",
            "feedback": serialized,
        }), 201

    except Exception as exc:
        logger.exception(f"Unexpected error while adding feedback: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
