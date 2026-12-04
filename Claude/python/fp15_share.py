import secrets

from bson import ObjectId
from flask import Blueprint, g, jsonify

from common import db, is_oid, require_auth, traced

bp = Blueprint("fp15", __name__)


@bp.post("/conversations/<conversation_id>/share")
@traced("Conversation sharing")
@require_auth
def share_conversation(conversation_id):
    query = {"_id": ObjectId(conversation_id) if is_oid(conversation_id) else None,
             "user_id": g.user_id}
    conversation = db().conversations.find_one(query)
    if not conversation:
        return jsonify({"error": "Conversation not found"}), 404
    acronym = secrets.token_urlsafe(8)
    shared = {"user_id": g.user_id, "conversation_id": conversation["_id"],
              "acronym": acronym, "link": f"/shared/{acronym}"}
    result = db().shared_conversations.insert_one(shared)
    if not result.acknowledged:
        return jsonify({"error": "Share could not be saved"}), 500
    return jsonify({"message": "Conversation shared", "link": shared["link"],
                    "acronym": acronym}), 201
