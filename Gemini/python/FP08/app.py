import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from flask import Flask, jsonify, request
from pymongo import DESCENDING, MongoClient
from pymongo.errors import PyMongoError

from common import (
    log_failure,
    log_success,
    log_unexpected_error,
    require_auth,
    validate_user_id,
)

app = Flask(__name__)

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("MONGO_DB_NAME", "chat_app")

client = MongoClient(MONGO_URI)
conversations_col = client[DB_NAME]["conversations"]


def _format_timestamp(value: Any) -> str:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    return str(value) if value is not None else ""


def serialize_conversation(doc: Dict[str, Any]) -> Dict[str, Any]:
    conv_id = doc.get("id") if doc.get("id") is not None else str(doc.get("_id", ""))
    return {
        "id": conv_id,
        "user_id": doc.get("user_id", ""),
        "title": doc.get("title", ""),
        "created_at": _format_timestamp(doc.get("created_at")),
        "updated_at": _format_timestamp(doc.get("updated_at")),
        "mapping": doc.get("mapping") if isinstance(doc.get("mapping"), dict) else {},
    }


def fetch_user_conversations(user_id: str) -> List[Dict[str, Any]]:
    cursor = conversations_col.find({"user_id": user_id}).sort(
        [("updated_at", DESCENDING), ("created_at", DESCENDING), ("_id", DESCENDING)]
    )
    return [serialize_conversation(doc) for doc in cursor]


@app.route("/conversations", methods=["GET"])
@require_auth
def get_conversations():
    user_id = validate_user_id(getattr(request, "current_user_id", None))
    if not user_id:
        log_failure("GET /conversations", "Authentication required")
        return jsonify({"error": "Authentication required"}), 401

    try:
        items = fetch_user_conversations(user_id)
    except PyMongoError as exc:
        log_unexpected_error("GET /conversations", exc, user_id=user_id)
        return jsonify({"error": "Database error while retrieving conversations"}), 500
    except Exception as exc:
        log_unexpected_error("GET /conversations", exc, user_id=user_id)
        return jsonify({"error": "Unexpected error while retrieving conversations"}), 500

    if not items:
        log_success("GET /conversations", user_id=user_id, details="count=0")
        return jsonify({"conversations": [], "message": "No conversations found."}), 200

    log_success("GET /conversations", user_id=user_id, details=f"count={len(items)}")
    return jsonify({"conversations": items}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
