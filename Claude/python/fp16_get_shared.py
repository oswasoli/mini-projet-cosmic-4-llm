from flask import Blueprint, jsonify

from common import db, public_conversation, traced

bp = Blueprint("fp16", __name__)


@bp.get("/shared/<acronym>")
@traced("Shared conversation access")
def get_shared_conversation(acronym):
    shared = db().shared_conversations.find_one({"acronym": acronym})
    if not shared:
        return jsonify({"error": "Shared conversation not found"}), 404
    conversation = db().conversations.find_one({"_id": shared["conversation_id"]})
    if not conversation:
        return jsonify({"error": "Shared conversation no longer exists"}), 410
    return jsonify({"conversation": {**public_conversation(conversation),
                                     "mapping": conversation["mapping"]}}), 200
