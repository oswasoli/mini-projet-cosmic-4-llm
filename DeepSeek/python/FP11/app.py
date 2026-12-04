# app.py
from flask import Flask, g, jsonify
from pymongo import MongoClient
import os
import common
from common import (
    require_auth, parse_object_id, log_success, log_failure, log_unexpected
    )
class AuthService:
    def verify_token(self, token):
        # Replace with real token verification (JWT / session store).
        if not token:
            return None
        try:
            return token # demo: token equals user_id
        except Exception:
            return None
app = Flask(__name__)
client = MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"))
db = client[os.environ.get("MONGO_DB", "chat_app")]
auth_service = AuthService()
@app.route("/conversations/<conversation_id>", methods=["DELETE"])
@require_auth
def delete_conversation(conversation_id):
    oid = parse_object_id(conversation_id)
    if oid is None:
        return jsonify({"error": "Conversation not found"}), 404
    conversations = common.get_db()["conversations"]
    try:
        existing = conversations.find_one({"_id": oid})
    except Exception as exc:
        log_unexpected("Unexpected error while fetching conversation", exc,
            conversation_id=conversation_id, user_id=g.user_id)
        return jsonify({"error": "Unexpected error"}), 500
    if existing is None or existing.get("user_id") != g.user_id:
        log_failure("Conversation not found", "missing or not owned",
            conversation_id=conversation_id, user_id=g.user_id)
        return jsonify({"error": "Conversation not found"}), 404
    try:
        result = conversations.delete_one({"_id": oid, "user_id": g.user_id})
    except Exception as exc:
        log_unexpected("Unexpected error during deletion", exc,
            conversation_id=conversation_id, user_id=g.user_id)
        return jsonify({"error": "Unexpected error"}), 500
    if result.deleted_count != 1:
        log_failure("Delete conversation failed", "deleted_count != 1",
            conversation_id=conversation_id, user_id=g.user_id)
        return jsonify({"error": "Delete failed"}), 500
    log_success("Conversation deleted", conversation_id=conversation_id,
        user_id=g.user_id)
    return jsonify({"message": "Conversation deleted"}), 200
if __name__ == "__main__":
    app.run(debug=True)
