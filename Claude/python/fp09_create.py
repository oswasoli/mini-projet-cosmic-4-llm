from flask import Blueprint, g, jsonify, request

from common import db, now, public_conversation, require_auth, traced

bp = Blueprint("fp09", __name__)


@bp.post("/conversations")
@traced("Conversation creation")
@require_auth
def create_conversation():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title or len(title) > 100:
        return jsonify({"error": "Title must contain 1 to 100 characters"}), 400
    created_at = now()
    conversation = {"user_id": g.user_id, "title": title, "mapping": {},
                    "created_at": created_at, "updated_at": created_at}
    result = db().conversations.insert_one(conversation)
    if not result.acknowledged:
        return jsonify({"error": "Conversation could not be created"}), 500
    conversation["_id"] = result.inserted_id
    return jsonify({"message": "Conversation created",
                    "conversation": public_conversation(conversation)}), 201
