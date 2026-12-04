from flask import Blueprint, g, jsonify

from common import db, public_conversation, require_auth, traced

bp = Blueprint("fp08", __name__)


@bp.get("/conversations")
@traced("Conversation history access")
@require_auth
def view_history():
    found = db().conversations.find({"user_id": g.user_id})
    conversations = [public_conversation(item) for item in found]
    if not conversations:
        return jsonify({"message": "No conversation yet", "conversations": []}), 200
    conversations.sort(key=lambda item: item["updated_at"], reverse=True)
    return jsonify({"conversations": conversations}), 200
