import os

from datetime import datetime, timezone

from flask import Flask, request
from flask_pymongo import PyMongo
from flask_cors import CORS
from pymongo.errors import PyMongoError
from bson import ObjectId

from common import (
    error_response,
    success_response,
    require_authentication,
    validate_title,
    validate_object_id,
    serialize_conversation,
    log_success,
    log_failure,
    log_unexpected_error
)


app = Flask(__name__)

CORS(app)

app.config["MONGO_URI"] = os.environ.get(
    "MONGO_URI",
    "mongodb://localhost:27017/llm_database"
)

mongo = PyMongo(app)

conversations_collection = mongo.db.conversations


# -------------------------
# Rename conversation
# -------------------------

@app.route("/conversations/<conversation_id>", methods=["PATCH"])
@require_authentication
def rename_conversation(user_id, conversation_id):

    try:

        # Validate conversation ID
        if not validate_object_id(conversation_id):

            log_failure(
                "Conversation not found",
                user_id,
                conversation_id
            )

            return error_response(
                "Conversation not found",
                404
            )

        conversation_object_id = ObjectId(conversation_id)

        # Find conversation belonging to authenticated user
        conversation = conversations_collection.find_one({
            "_id": conversation_object_id,
            "user_id": user_id
        })

        if not conversation:

            log_failure(
                "Conversation not found",
                user_id,
                conversation_id
            )

            return error_response(
                "Conversation not found",
                404
            )

        # Read request data
        data = request.get_json(silent=True) or {}

        title = data.get("title")

        # Validate title
        if not validate_title(title):

            log_failure(
                "Invalid title",
                user_id,
                conversation_id
            )

            return error_response(
                "Invalid title: title must contain between 1 and 100 characters",
                400
            )

        title = title.strip()

        # Update title and modification date
        result = conversations_collection.update_one(
            {
                "_id": conversation_object_id,
                "user_id": user_id
            },
            {
                "$set": {
                    "title": title,
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )

        if result.matched_count == 0:

            log_failure(
                "Conversation not found",
                user_id,
                conversation_id
            )

            return error_response(
                "Conversation not found",
                404
            )

        # Retrieve updated conversation
        updated_conversation = conversations_collection.find_one({
            "_id": conversation_object_id,
            "user_id": user_id
        })

        if not updated_conversation:

            log_failure(
                "Conversation update failure",
                user_id,
                conversation_id
            )

            return error_response(
                "Conversation update failed",
                500
            )

        log_success(
            user_id,
            conversation_id
        )

        return success_response(
            "Conversation renamed successfully",
            {
                "conversation": serialize_conversation(
                    updated_conversation
                )
            }
        )

    except PyMongoError:

        log_failure(
            "Database update failure",
            user_id,
            conversation_id
        )

        return error_response(
            "Conversation update failed",
            500
        )

    except Exception:

        log_unexpected_error()

        return error_response(
            "Internal server error",
            500
        )


if __name__ == "__main__":

    app.run(
        debug=True,
        port=5000
    )
