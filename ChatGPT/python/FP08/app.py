import os

from flask import Flask
from flask_pymongo import PyMongo
from flask_cors import CORS
from pymongo.errors import PyMongoError

from common import (
    error_response,
    success_response,
    require_authentication,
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
# View conversations history
# -------------------------

@app.route("/conversations", methods=["GET"])
@require_authentication
def get_conversations(user_id):

    try:

        # Retrieve only conversations belonging to this user
        conversations = list(
            conversations_collection.find({
                "user_id": user_id
            }).sort(
                "updated_at",
                -1
            )
        )

        # Handle empty history
        if not conversations:

            log_success(user_id, 0)

            return success_response(
                "No conversations found",
                {
                    "conversations": []
                }
            )

        # Serialize conversations
        result = [
            serialize_conversation(conversation)
            for conversation in conversations
        ]

        log_success(
            user_id,
            len(result)
        )

        return success_response(
            "Conversation history retrieved successfully",
            {
                "conversations": result
            }
        )

    except PyMongoError:

        log_failure(
            "Database retrieval failure",
            user_id
        )

        return error_response(
            "Database retrieval failed",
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
