import os
import uuid
from datetime import datetime
from bson import ObjectId
from flask import Flask, g, jsonify, request
from common import (
    get_db,
    require_auth,
    get_owned_conversation,
    find_message_in_conversation,
    find_parent_question,
    extract_text,
    log_success,
    log_failure,
    log_unexpected,
    )
app = Flask(__name__)
def _generate_reply(question_text):
    # Placeholder model call; replace with real generation logic.
    if not question_text:
        raise ValueError("empty question")
    return "Regenerated answer to: " + question_text
def _build_reply_message(question_message, answer_text, user_id):
    now = datetime.utcnow()
    message_id = str(uuid.uuid4())
    message = {
        "_id": message_id,
        "id": message_id,
        "user_id": user_id,
        "content": {
        "content_type": "text",
        "parts": [answer_text],
        },
        "author": {
        "role": "assistant",
        "name": "assistant",
        },
        "created_at": now,
        "updated_at": now,
        }
    return message_id, message
@app.route("/conversations/<conversation_id>/messages/<message_id>/regenerate",
    methods=["POST"])
@require_auth
def regenerate_response(conversation_id, message_id):
    db = get_db()
    user_id = g.user_id
    try:
        conversation = get_owned_conversation(db, conversation_id, user_id)
        if conversation is None:
            log_failure(message_id, conversation_id, "conversation_not_found")
            return jsonify({"error": "Conversation not found"}), 404
        node = find_message_in_conversation(conversation, message_id)
        if node is None:
            log_failure(message_id, conversation_id, "message_not_found")
            return jsonify({"error": "Message not found"}), 404
        question_message = find_parent_question(conversation, node)
        if question_message is None:
            log_failure(message_id, conversation_id, "bad_stored_question")
            return jsonify({"error": "Bad stored file or text"}), 422
        question_text = extract_text(question_message)
        if question_text is None:
            log_failure(message_id, conversation_id, "bad_stored_text")
            return jsonify({"error": "Bad stored file or text"}), 422
        try:
            answer_text = _generate_reply(question_text)
        except Exception as exc:
            log_failure(message_id, conversation_id, "generation_failure")
            return jsonify({"error": "Generation failure"}), 502
        if not answer_text:
            log_failure(message_id, conversation_id, "empty_generation")
            return jsonify({"error": "Generation failure"}), 502
        new_id, new_message = _build_reply_message(question_message, answer_text, user_id)
        mapping = conversation.get("mapping", {}) or {}
        parent_id = node.get("parent")
        children = node.get("children") or []
        mapping[new_id] = {
            "id": new_id,
            "parent": parent_id,
            "children": [],
            "message": new_message,
            }
        children.append(new_id)
        node["children"] = children
        mapping[str(message_id)] = node
        if isinstance(parent_id, str):
            parent_node = mapping.get(parent_id)
            if parent_node is not None:
                sibling_children = parent_node.get("children") or []
                if new_id not in sibling_children:
                    sibling_children.append(new_id)
                parent_node["children"] = sibling_children
                mapping[parent_id] = parent_node
        update_result = db.conversations.update_one(
            {"_id": ObjectId(conversation_id), "user_id": user_id},
            {"$set": {"mapping": mapping, "updated_at": datetime.utcnow()}},
            )
        if update_result.modified_count != 1:
            log_failure(message_id, conversation_id, "save_failure")
            return jsonify({"error": "Save failure"}), 500
        log_success(new_id, conversation_id)
        return jsonify({"message": new_message}), 201
    except Exception as exc:
        log_unexpected(conversation_id, exc)
        return jsonify({"error": "Unexpected error"}), 500
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
