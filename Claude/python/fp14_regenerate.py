from bson import ObjectId
from flask import Blueprint, current_app, g, jsonify

from common import db, is_oid, now, require_auth, traced
from fp13_generate import MAX_FILE_CHARS, new_node

bp = Blueprint("fp14", __name__)


@bp.post("/conversations/<conversation_id>/messages/<message_id>/regenerate")
@traced("Response regeneration")
@require_auth
def regenerate_response(conversation_id, message_id):
    query = {"_id": ObjectId(conversation_id) if is_oid(conversation_id) else None,
             "user_id": g.user_id}
    conversation = db().conversations.find_one(query)
    if not conversation:
        return jsonify({"error": "Conversation not found"}), 404
    mapping = conversation["mapping"]
    question = mapping.get(mapping.get(message_id, {}).get("parent"))
    if not question:
        return jsonify({"error": "Message not found"}), 404
    parts = question["message"]["content"]["parts"]
    if len(parts) > 1 and len(parts[1]) > MAX_FILE_CHARS:
        return jsonify({"error": "Prompt file exceeds the size limit"}), 400
    if not parts or not parts[0].strip():
        return jsonify({"error": "Text prompt is required"}), 400
    try:
        answer = current_app.config["LLM"](parts)
    except (TimeoutError, ConnectionError):
        return jsonify({"error": "Response generation failed"}), 502
    reply = new_node(question["id"], "assistant", "bot", [answer])
    question["children"].append(reply["id"])
    mapping[reply["id"]] = reply
    result = db().conversations.update_one(
        query, {"$set": {"mapping": mapping, "updated_at": now()}})
    if result.matched_count != 1:
        return jsonify({"error": "Response could not be saved"}), 500
    return jsonify({"message": "Response regenerated", "reply": reply}), 201
