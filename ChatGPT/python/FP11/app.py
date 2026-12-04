import os

from flask import Flask
from flask_pymongo import PyMongo
from flask_cors import CORS
from pymongo.errors import PyMongoError
from bson import ObjectId

from common import (
    error_response,
    success_response,
    require_authentication,
    validate_object_id,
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
# Delete conversation
# -------------------------

@app.route(
    "/conversations/<conversation_id>",
    methods=["DELETE"]
)
@require_authentication
def delete_conversation(user_id, conversation_id):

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

        # Delete only the authenticated user's conversation
        result = conversations_collection.delete_one({
            "_id": conversation_object_id,
            "user_id": user_id
        })

        if result.deleted_count != 1:

            log_failure(
                "Database delete failure",
                user_id,
                conversation_id
            )

            return error_response(
                "Conversation delete failed",
                500
            )

        log_success(
            user_id,
            conversation_id
        )

        return success_response(
            "Conversation deleted successfully"
        )

    except PyMongoError:

        log_failure(
            "Database delete failure",
            user_id,
            conversation_id
        )

        return error_response(
            "Conversation delete failed",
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
