from datetime import datetime
from flask import Flask, jsonify, request
from common import (
    db,
    log_failure,
    log_success,
    log_unexpected,
    require_auth,
    validate_title,
    )
app = Flask(__name__)
def _serialize(doc):
    return {
        "id": str(doc["_id"]),
        "user_id": doc["user_id"],
        "title": doc["title"],
        "created_at": doc["created_at"].isoformat(),
        "updated_at": doc["updated_at"].isoformat(),
        "mapping": doc.get("mapping", {}),
        }
@app.post("/conversations")
def create_conversation():
    user_id, auth_error, status = require_auth()
    if auth_error:
        return jsonify(auth_error), status
    body = request.get_json(silent=True) or {}
    title, title_error = validate_title(body.get("title"))
    if title_error:
        log_failure(user_id, title_error)
        return jsonify({"error": title_error}), 400
    now = datetime.utcnow()
    doc = {
        "user_id": user_id,
        "title": title,
        "created_at": now,
        "updated_at": now,
        "mapping": {},
        }
    try:
        result = db.conversations.insert_one(doc)
    except Exception as exc:
        log_unexpected(user_id, exc)
        return jsonify({"error": "Creation failed"}), 500
    if not result.inserted_id:
        log_failure(user_id, "insert returned no id")
        return jsonify({"error": "Creation failed"}), 500
    log_success(user_id, result.inserted_id)
    doc["_id"] = result.inserted_id
    return jsonify({"message": "Conversation created", "conversation": _serialize(doc)}), 201
