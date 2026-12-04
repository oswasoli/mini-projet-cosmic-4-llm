import uuid
from datetime import datetime, timezone
from flask import Flask, request, jsonify, g
from pymongo import MongoClient
from common import (
    error_response,
    require_auth,
    parse_object_id,
    validate_file,
    log_success,
    log_failure,
    log_unexpected,
    )
app = Flask(__name__)
client = MongoClient("mongodb://localhost:27017")
db = client["fp13"]
conversations = db["conversations"]
users = db["users"]
def now():
    return datetime.now(timezone.utc)
def call_llm(prompt):
    """Injected LLM call. Must raise on failure."""
    # Placeholder: replace with real LLM integration.
    if not prompt:
        raise ValueError("empty prompt")
    return "Réponse générée: " + prompt
def make_message(user_id, role, name, text):
    return {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "content": {"content_type": "text", "parts": [text]},
        "author": {"role": role, "name": name},
        "created_at": now(),
        "updated_at": now(),
        }
def build_prompt(text, file_name, file_content):
    if file_content:
        return f"{text}\n\n[Fichier {file_name}]\n{file_content}"
    return text
@app.route("/conversations/<conv_id>/messages", methods=["POST"])
@require_auth(users)
def generate_response(conv_id):
    user_id = str(g.user["_id"])
    oid = parse_object_id(conv_id)
    if oid is None:
        log_failure("generate_response", "not_found", conv_id=conv_id)
        return error_response("Conversation not found", 404)
    conversation = conversations.find_one({"_id": oid, "user_id": user_id})
    if conversation is None:
        log_failure("generate_response", "not_found", conv_id=conv_id)
        return error_response("Conversation not found", 404)
    body = request.get_json(silent=True) or {}
    text = body.get("text")
    if not isinstance(text, str) or not text.strip():
        log_failure("generate_response", "empty_text", conv_id=conv_id)
        return error_response("Text must not be empty", 400)
    ok, file_name, file_content, file_err = validate_file(body.get("file"))
    if not ok:
        log_failure("generate_response", "bad_file", conv_id=conv_id, reason=file_err)
        return error_response(file_err, 400)
    parent_id = body.get("parent")
    if parent_id is not None and not isinstance(parent_id, str):
        log_failure("generate_response", "bad_parent", conv_id=conv_id)
        return error_response("Invalid parent", 400)
    mapping = conversation.get("mapping", {})
    if parent_id is not None and parent_id not in mapping:
        log_failure("generate_response", "not_found_parent", conv_id=conv_id)
        return error_response("Parent message not found", 404)
    prompt = build_prompt(text, file_name, file_content)
    try:
        reply_text = call_llm(prompt)
    except Exception as exc:
        log_unexpected("generate_response", exc, conv_id=conv_id)
        return error_response("Generation failed", 502)
    question = make_message(user_id, "user", g.user.get("name", "User"), text)
    reply = make_message(user_id, "assistant", "Assistant", reply_text)
    question_entry = {"id": question["id"], "parent": parent_id, "children": [reply["id"]], "message":
        question}
    reply_entry = {"id": reply["id"], "parent": question["id"], "children": [], "message": reply}
    updates = {
        f"mapping.{question['id']}": question_entry,
        f"mapping.{reply['id']}": reply_entry,
        "updated_at": now(),
        }
    if parent_id is not None:
        updates[f"mapping.{parent_id}.children"] = mapping[parent_id]["children"] + [question["id"]]
    try:
        result = conversations.update_one({"_id": oid, "user_id": user_id}, {"$set": updates})
        if result.modified_count == 0:
            raise RuntimeError("no document modified")
    except Exception as exc:
        log_unexpected("generate_response", exc, conv_id=conv_id)
        return error_response("Save failed", 500)
    log_success("generate_response", conv_id=conv_id, question_id=question["id"],
        reply_id=reply["id"])
    return jsonify({"message": reply}), 201
if __name__ == "__main__":
    app.run(debug=True)
