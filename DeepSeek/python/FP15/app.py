# app.py
import secrets
import string
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import Flask, jsonify, request
from pymongo.errors import PyMongoError
from common import get_db, require_auth, log_success, log_failure, log_unexpected
app = Flask(__name__)
def _now():
    return datetime.now(timezone.utc)
def _to_object_id(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None
def _generate_acronym(length=10):
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))
def _build_link(acronym):
    base = request.host_url.rstrip("/")
    return f"{base}/shared/{acronym}"
@app.route("/conversations/<conversation_id>/share", methods=["POST"])
@require_auth
def share_conversation(user_id, conversation_id):
    action = "share_conversation"
    try:
        oid = _to_object_id(conversation_id)
        if oid is None:
            log_failure(action, user_id, "invalid_conversation_id", conversation_id=conversation_id)
            return jsonify({"error": "Conversation not found"}), 404
        db = get_db()
        conversation = db.conversations.find_one({"_id": oid, "user_id": user_id})
        if not conversation:
            log_failure(action, user_id, "conversation_not_found", conversation_id=conversation_id)
            return jsonify({"error": "Conversation not found"}), 404
        acronym = _generate_acronym()
        link = _build_link(acronym)
        shared = {
            "user_id": user_id,
            "conversation_id": str(oid),
            "link": link,
            "acronym": acronym,
            "created_at": _now(),
            }
        try:
            result = db.shared_conversations.insert_one(shared)
        except PyMongoError as exc:
            log_failure(action, user_id, "save_failure", error=str(exc))
            return jsonify({"error": "Unable to save shared conversation"}), 500
        payload = {
            "id": str(result.inserted_id),
            "user_id": user_id,
            "conversation_id": str(oid),
            "link": link,
            "acronym": acronym,
            }
        log_success(action, user_id, shared_id=payload["id"], conversation_id=str(oid))
        return jsonify(payload), 201
    except Exception as exc:
        log_unexpected(action, user_id, exc)
        return jsonify({"error": "Unexpected server error"}), 500
if __name__ == "__main__":
    app.run(debug=True)
