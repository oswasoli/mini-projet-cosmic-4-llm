import logging
from flask import Flask, jsonify
from pymongo import MongoClient
from common import (
    ApiError,
    json_error,
    log_failure,
    log_success,
    log_unexpected,
    require_auth,
    to_iso,
    )
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app")
app = Flask(__name__)
client = MongoClient("mongodb://localhost:27017")
db = client["app_db"]
conversations = db["conversations"]
users = db["users"]
def serialize_conversation(doc):
    return {
        "id": str(doc["_id"]),
        "user_id": str(doc["user_id"]),
        "title": doc.get("title", ""),
        "created_at": to_iso(doc.get("created_at")),
        "updated_at": to_iso(doc.get("updated_at")),
        "mapping": doc.get("mapping", {}),
        }
@app.errorhandler(ApiError)
def handle_api_error(error):
    return json_error(error)
@app.errorhandler(Exception)
def handle_unexpected(error):
    log_unexpected("unhandled_exception", error)
    return {"error": {"code": "internal_error", "message": "Unexpected server error"}}, 500
@app.route("/conversations", methods=["GET"])
def list_conversations():
    try:
        user = require_auth(users)
    except ApiError as error:
        log_failure("list_conversations", error.code, path="/conversations")
        raise
    try:
        cursor = conversations.find({"user_id": user["_id"]}).sort("updated_at", -1)
        items = [serialize_conversation(doc) for doc in cursor]
    except Exception as exc:
        log_unexpected("list_conversations", exc, user_id=str(user["_id"]))
        raise
    if not items:
        log_success("list_conversations", user_id=str(user["_id"]), count=0)
        return jsonify({"conversations": [], "message": "No conversations yet"}), 200
    log_success("list_conversations", user_id=str(user["_id"]), count=len(items))
    return jsonify({"conversations": items, "message": "Conversations retrieved"}), 200
if __name__ == "__main__":
    app.run(debug=True)
