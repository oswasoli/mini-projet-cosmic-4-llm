from bson import ObjectId
from flask import Blueprint, current_app, g, jsonify, request

from common import db, is_oid, now, require_auth, traced

bp = Blueprint("fp13", __name__)

ALLOWED_FILES = (".txt", ".md", ".csv")
MAX_FILE_CHARS = 20000


def new_node(parent, role, name, parts):
    stamp = now().isoformat()
    message = {"id": str(ObjectId()), "user_id": str(g.user_id),
               "author": {"role": role, "name": name},
               "content": {"content_type": "text", "parts": parts},
               "created_at": stamp, "updated_at": stamp}
    return {"id": message["id"], "parent": parent, "children": [], "message": message}


@bp.post("/conversations/<conversation_id>/messages")
@traced("Response generation")
@require_auth
def generate_response(conversation_id):
    data = request.get_json(silent=True) or {}
    query = {"_id": ObjectId(conversation_id) if is_oid(conversation_id) else None,
             "user_id": g.user_id}
    conversation = db().conversations.find_one(query)
    if not conversation:
        return jsonify({"error": "Conversation not found"}), 404
    file = data.get("file")
    if file and (not str(file.get("name", "")).endswith(ALLOWED_FILES)
                 or len(file.get("content", "")) > MAX_FILE_CHARS):
        return jsonify({"error": "Unsupported or oversized prompt file"}), 400
    text = str(data.get("text", "")).strip()
    if not text:
        return jsonify({"error": "Text prompt is required"}), 400
    parts = [text, file["content"]] if file else [text]
    try:
        answer = current_app.config["LLM"](parts)
    except (TimeoutError, ConnectionError):
        return jsonify({"error": "Response generation failed"}), 502
    mapping = conversation["mapping"]
    parent = data.get("parent")
    question = new_node(parent, "user", "user", parts)
    reply = new_node(question["id"], "assistant", "bot", [answer])
    question["children"].append(reply["id"])
    if parent in mapping:
        mapping[parent]["children"].append(question["id"])
    mapping.update({question["id"]: question, reply["id"]: reply})
    result = db().conversations.update_one(
        query, {"$set": {"mapping": mapping, "updated_at": now()}})
    if result.matched_count != 1:
        return jsonify({"error": "Response could not be saved"}), 500
    return jsonify({"message": "Response generated", "question": question,
                    "reply": reply}), 201
