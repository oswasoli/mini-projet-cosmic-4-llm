from bson import ObjectId
from flask import Blueprint, g, jsonify, request

from common import db, is_oid, now, require_auth, traced

bp = Blueprint("fp17", __name__)

RATINGS = ("like", "dislike")


@bp.post("/conversations/<conversation_id>/messages/<message_id>/feedback")
@traced("Feedback addition")
@require_auth
def add_feedback(conversation_id, message_id):
    data = request.get_json(silent=True) or {}
    query = {"_id": ObjectId(conversation_id) if is_oid(conversation_id) else None,
             "user_id": g.user_id}
    conversation = db().conversations.find_one(query)
    if not conversation:
        return jsonify({"error": "Conversation not found"}), 404
    if message_id not in conversation["mapping"]:
        return jsonify({"error": "Message not found"}), 404
    rating = data.get("rating")
    if rating not in RATINGS:
        return jsonify({"error": "Rating must be like or dislike"}), 400
    stamp = now()
    feedback = {"user_id": g.user_id, "conversation_id": conversation["_id"],
                "message_id": message_id, "rating": rating,
                "created_at": stamp, "updated_at": stamp}
    result = db().message_feedbacks.insert_one(feedback)
    if not result.acknowledged:
        return jsonify({"error": "Feedback could not be saved"}), 500
    return jsonify({"message": "Feedback added", "rating": rating}), 201
