from bson import ObjectId
from flask import Blueprint, g, jsonify

from common import db, is_oid, require_auth, traced

bp = Blueprint("fp11", __name__)


@bp.delete("/conversations/<conversation_id>")
@traced("Conversation deletion")
@require_auth
def delete_conversation(conversation_id):
    query = {"_id": ObjectId(conversation_id) if is_oid(conversation_id) else None,
             "user_id": g.user_id}
    if not db().conversations.find_one(query):
        return jsonify({"error": "Conversation not found"}), 404
    result = db().conversations.delete_one(query)
    if result.deleted_count != 1:
        return jsonify({"error": "Conversation could not be deleted"}), 500
    return jsonify({"message": "Conversation deleted"}), 200
