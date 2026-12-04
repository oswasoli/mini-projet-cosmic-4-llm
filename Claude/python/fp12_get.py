from bson import ObjectId
from flask import Blueprint, g, jsonify

from common import db, is_oid, public_conversation, require_auth, traced

bp = Blueprint("fp12", __name__)


@bp.get("/conversations/<conversation_id>")
@traced("Conversation access")
@require_auth
def get_conversation(conversation_id):
    query = {"_id": ObjectId(conversation_id) if is_oid(conversation_id) else None,
             "user_id": g.user_id}
    conversation = db().conversations.find_one(query)
    if not conversation:
        return jsonify({"error": "Conversation not found"}), 404
    return jsonify({"conversation": {**public_conversation(conversation),
                                     "mapping": conversation["mapping"]}}), 200
