from typing import Optional
from flask import Flask, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    parse_object_id,
    validate_acronym,
    serialize_shared_conversation,
    serialize_conversation,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP16_GetSharedConversation")
db = get_db()
shared_conversations_collection = db["shared_conversations"]
conversations_collection = db["conversations"]


def find_conversation_by_id(conv_id: str) -> Optional[dict]:
    if not conv_id or not isinstance(conv_id, str):
        return None
    object_id = parse_object_id(conv_id)
    if object_id:
        doc = conversations_collection.find_one({"_id": object_id})
        if doc:
            return doc
    return conversations_collection.find_one({"id": conv_id.strip()})


@app.route("/shared/<acronym>", methods=["GET"])
def get_shared_conversation(acronym: str):
    try:
        clean_acronym = validate_acronym(acronym)
        if not clean_acronym:
            logger.warning("Get shared conversation failed: Shared link not found (empty acronym)")
            return jsonify({"error": "Shared link not found"}), 404

        shared_doc = shared_conversations_collection.find_one({"acronym": clean_acronym})
        if not shared_doc:
            logger.warning(
                f"Get shared conversation failed for acronym='{clean_acronym}': Shared link not found"
            )
            return jsonify({"error": "Shared link not found"}), 404

        conv_id = str(shared_doc.get("conversation_id", "")).strip()
        conv_doc = find_conversation_by_id(conv_id)
        if not conv_doc:
            logger.warning(
                f"Get shared conversation failed for acronym='{clean_acronym}', conversation_id='{conv_id}': Deleted conversation"
            )
            return jsonify({"error": "Deleted conversation"}), 404

        serialized_shared = serialize_shared_conversation(shared_doc)
        serialized_conv = serialize_conversation(conv_doc)

        logger.info(
            f"Get shared conversation succeeded for acronym='{clean_acronym}', conversation_id='{serialized_conv['id']}'"
        )
        return jsonify({
            "message": "Shared conversation retrieved successfully",
            "shared_conversation": serialized_shared,
            "conversation": serialized_conv,
            "mapping": serialized_conv["mapping"],
        }), 200

    except Exception as exc:
        logger.exception(f"Unexpected error while getting shared conversation: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
