import os
import secrets
import string
from datetime import datetime, timezone

from bson import ObjectId
from flask import Flask, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from pymongo.errors import PyMongoError, DuplicateKeyError

from common import (
    error_response,
    log_failure,
    log_success,
    log_unexpected,
    require_authentication,
    validate_object_id
)

app = Flask(__name__)
CORS(app)

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
DATABASE_NAME = os.environ.get("DATABASE_NAME", "llm_database")
PUBLIC_BASE_URL = os.environ.get(
    "PUBLIC_BASE_URL",
    "http://localhost:3000/shared"
)

client = MongoClient(MONGO_URI)
db = client[DATABASE_NAME]

conversations_collection = db["conversations"]
shared_conversations_collection = db["shared_conversations"]

shared_conversations_collection.create_index(
    "acronym",
    unique=True
)


def generate_acronym(length=10):
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def create_share_link(acronym):
    return f"{PUBLIC_BASE_URL.rstrip('/')}/{acronym}"


def create_shared_conversation(user_id, conversation_id):
    now = datetime.now(timezone.utc)

    for _ in range(5):
        acronym = generate_acronym()
        link = create_share_link(acronym)

        shared_document = {
            "user_id": user_id,
            "conversation_id": conversation_id,
            "link": link,
            "acronym": acronym,
            "created_at": now
        }

        try:
            result = shared_conversations_collection.insert_one(
                shared_document
            )

            return {
                "id": str(result.inserted_id),
                "user_id": str(user_id),
                "conversation_id": str(conversation_id),
                "link": link,
                "acronym": acronym
            }

        except DuplicateKeyError:
            continue

    raise RuntimeError("Unable to generate a unique sharing acronym")


@app.route("/conversations/<conversation_id>/share", methods=["POST"])
@require_authentication
def share_conversation(conversation_id):
    if not validate_object_id(conversation_id):
        log_failure("Conversation sharing failed", "Invalid conversation ID")
        return error_response("Conversation not found", 404)

    user_id = ObjectId(str(request.current_user_id))
    conversation_object_id = ObjectId(conversation_id)

    try:
        conversation = conversations_collection.find_one({
            "_id": conversation_object_id,
            "user_id": user_id
        })

        if conversation is None:
            log_failure(
                "Conversation sharing failed",
                "Conversation not found or does not belong to the user"
            )
            return error_response("Conversation not found", 404)

    except PyMongoError as exc:
        log_failure("Conversation lookup failed", exc)
        return error_response("Unable to retrieve conversation", 500)

    try:
        shared_conversation = create_shared_conversation(
            user_id,
            conversation_object_id
        )

        log_success(
            f"Conversation {conversation_id} shared by user {user_id}"
        )

        return jsonify({
            "message": "Conversation shared successfully",
            "shared_conversation": shared_conversation
        }), 201

    except PyMongoError as exc:
        log_failure("Shared conversation save failed", exc)
        return error_response("Unable to save shared conversation", 500)

    except Exception:
        log_unexpected("Unexpected error while sharing conversation")
        return error_response("Internal server error", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
