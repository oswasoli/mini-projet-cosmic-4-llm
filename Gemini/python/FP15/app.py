from typing import Optional
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    parse_object_id,
    generate_acronym,
    build_share_link,
    serialize_shared_conversation,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP15_ShareConversation")
db = get_db()
conversations_collection = db["conversations"]
shared_conversations_collection = db["shared_conversations"]


def get_authenticated_user_id() -> Optional[str]:
    return decode_bearer_token(request.headers.get("Authorization"))


def find_user_conversation(conv_id: str, user_id: str) -> Optional[dict]:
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


def create_unique_acronym() -> str:
    acronym = generate_acronym()
    while shared_conversations_collection.find_one({"acronym": acronym}):
        acronym = generate_acronym()
    return acronym


@app.route("/conversations/<conversation_id>/share", methods=["POST"])
def share_conversation(conversation_id: str):
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            logger.warning("Share conversation failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        conv_doc = find_user_conversation(conversation_id, user_id)
        if not conv_doc:
            logger.warning(
                f"Share conversation failed for user_id='{user_id}', conversation_id='{conversation_id}': Not found"
            )
            return jsonify({"error": "Not found"}), 404

        resolved_conv_id = str(conv_doc.get("_id", conv_doc.get("id", conversation_id)))
        acronym = create_unique_acronym()
        link = build_share_link(acronym)

        shared_doc = {
            "user_id": user_id,
            "conversation_id": resolved_conv_id,
            "link": link,
            "acronym": acronym,
        }

        insert_result = shared_conversations_collection.insert_one(shared_doc)
        if not insert_result.inserted_id:
            logger.error(
                f"Share conversation failed for user_id='{user_id}', conversation_id='{resolved_conv_id}': Save failure"
            )
            return jsonify({"error": "Save failure"}), 500

        shared_doc["_id"] = insert_result.inserted_id
        serialized = serialize_shared_conversation(shared_doc)

        logger.info(
            f"Share conversation succeeded for user_id='{user_id}', conversation_id='{resolved_conv_id}', acronym='{acronym}'"
        )
        return jsonify({
            "message": "Conversation shared successfully",
            "shared_conversation": serialized,
            "link": serialized["link"],
        }), 201

    except Exception as exc:
        logger.exception(f"Unexpected error while sharing conversation: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
