import os

from bson import ObjectId
from flask import Flask, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from common import (
    error_response,
    log_failure,
    log_success,
    log_unexpected,
    serialize_value,
    validate_acronym
)

app = Flask(__name__)
CORS(app)

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
DATABASE_NAME = os.environ.get("DATABASE_NAME", "llm_database")

client = MongoClient(MONGO_URI)
db = client[DATABASE_NAME]

shared_conversations_collection = db["shared_conversations"]
conversations_collection = db["conversations"]


def serialize_conversation(conversation):
    return {
        "id": str(conversation["_id"]),
        "user_id": str(conversation["user_id"]),
        "title": conversation.get("title", ""),
        "created_at": serialize_value(conversation.get("created_at")),
        "updated_at": serialize_value(conversation.get("updated_at")),
        "mapping": serialize_value(conversation.get("mapping", {}))
    }


def serialize_shared_conversation(shared, conversation):
    return {
        "id": str(shared["_id"]),
        "user_id": str(shared["user_id"]),
        "conversation_id": str(shared["conversation_id"]),
        "link": shared.get("link", ""),
        "acronym": shared.get("acronym", ""),
        "conversation": serialize_conversation(conversation)
    }


@app.route("/shared/<acronym>", methods=["GET"])
def get_shared_conversation(acronym):
    if not validate_acronym(acronym):
        log_failure(
            "Shared conversation retrieval failed",
            "Invalid sharing acronym"
        )
        return error_response("Shared link not found", 404)

    try:
        shared = shared_conversations_collection.find_one({
            "acronym": acronym.strip()
        })

        if shared is None:
            log_failure(
                "Shared conversation retrieval failed",
                "Sharing link does not exist"
            )
            return error_response("Shared link not found", 404)

        conversation_id = shared.get("conversation_id")
        owner_id = shared.get("user_id")

        if not isinstance(conversation_id, ObjectId):
            if not ObjectId.is_valid(str(conversation_id)):
                log_failure(
                    "Shared conversation retrieval failed",
                    "Invalid stored conversation ID"
                )
                return error_response("Conversation has been deleted", 404)

            conversation_id = ObjectId(str(conversation_id))

        if not isinstance(owner_id, ObjectId):
            if not ObjectId.is_valid(str(owner_id)):
                log_failure(
                    "Shared conversation retrieval failed",
                    "Invalid stored owner ID"
                )
                return error_response("Conversation has been deleted", 404)

            owner_id = ObjectId(str(owner_id))

        conversation = conversations_collection.find_one({
            "_id": conversation_id,
            "user_id": owner_id
        })

        if conversation is None:
            log_failure(
                "Shared conversation retrieval failed",
                "The original conversation has been deleted"
            )
            return error_response("Conversation has been deleted", 404)

        result = serialize_shared_conversation(shared, conversation)

        log_success(
            f"Shared conversation {acronym} retrieved successfully"
        )

        return jsonify({
            "shared_conversation": result
        }), 200

    except PyMongoError as exc:
        log_failure("Database retrieval failed", exc)
        return error_response("Unable to retrieve shared conversation", 500)

    except Exception:
        log_unexpected(
            "Unexpected error while retrieving shared conversation"
        )
        return error_response("Internal server error", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
