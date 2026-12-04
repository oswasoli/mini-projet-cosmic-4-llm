from bson import ObjectId
from flask import Blueprint, g, jsonify, request

from common import db, is_oid, now, require_auth, traced

bp = Blueprint("fp10", __name__)


@bp.patch("/conversations/<conversation_id>")
@traced("Conversation rename")
@require_auth
def rename_conversation(conversation_id):
    data = request.get_json(silent=True) or {}
    query = {"_id": ObjectId(conversation_id) if is_oid(conversation_id) else None,
             "user_id": g.user_id}
    if not db().conversations.find_one(query):
        return jsonify({"error": "Conversation not found"}), 404
    title = str(data.get("title", "")).strip()
    if not title or len(title) > 100:
        return jsonify({"error": "Title must contain 1 to 100 characters"}), 400
    changes = {"title": title, "updated_at": now()}
    result = db().conversations.update_one(query, {"$set": changes})
    if result.matched_count != 1:
        return jsonify({"error": "Title could not be updated"}), 500
    return jsonify({"message": "Conversation renamed", "title": title}), 200
