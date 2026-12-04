# app.py
from datetime import datetime
from flask import Flask, request, jsonify, g
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from common import (
    init_logging,
    require_auth,
    validate_title,
    parse_object_id,
    log_success,
    log_failure,
    log_unexpected,
    )
app = Flask(__name__)
init_logging()
client = MongoClient("mongodb://localhost:27017")
db = client["chat_app"]
conversations = db["conversations"]
@app.route("/conversations/<conversation_id>", methods=["PATCH"])
@require_auth
def rename_conversation(conversation_id):
    user_id = g.user_id
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or "title" not in payload:
        log_failure("rename_conversation", "Invalid title", user_id, conversation_id)
        return jsonify({"error": "Invalid title"}), 400
    is_valid, result = validate_title(payload.get("title"))
    if not is_valid:
        log_failure("rename_conversation", result, user_id, conversation_id)
        return jsonify({"error": result}), 400
    new_title = result
    oid = parse_object_id(conversation_id)
    if oid is None:
        log_failure("rename_conversation", "Conversation not found", user_id, conversation_id)
        return jsonify({"error": "Conversation not found"}), 404
    try:
        existing = conversations.find_one(
            {"_id": oid, "user_id": user_id}, {"_id": 1}
            )
        if existing is None:
            log_failure(
                "rename_conversation", "Conversation not found", user_id, conversation_id
                )
            return jsonify({"error": "Conversation not found"}), 404
        result_update = conversations.update_one(
            {"_id": oid, "user_id": user_id},
            {"$set": {"title": new_title, "updated_at": datetime.utcnow()}},
            )
        if result_update.matched_count == 0:
            log_failure(
                "rename_conversation", "Update failure", user_id, conversation_id
                )
            return jsonify({"error": "Update failure"}), 500
        log_success("rename_conversation", user_id, conversation_id)
        return jsonify({"message": "Conversation renamed"}), 200
    except PyMongoError as exc:
        log_unexpected("rename_conversation", exc, user_id, conversation_id)
        return jsonify({"error": "Update failure"}), 500
    except Exception as exc:
        log_unexpected("rename_conversation", exc, user_id, conversation_id)
        return jsonify({"error": "Unexpected error"}), 500
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
