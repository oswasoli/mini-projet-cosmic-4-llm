import os

from datetime import datetime, timezone

from flask import Flask, request
from flask_pymongo import PyMongo
from flask_cors import CORS
from pymongo.errors import PyMongoError

from common import (
    error_response,
    success_response,
    require_authentication,
    validate_title,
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
# Create conversation
# -------------------------

@app.route("/conversations", methods=["POST"])
@require_authentication
def create_conversation(user_id):

    try:

        # Read request data
        data = request.get_json(silent=True) or {}

        title = data.get("title")

        # Validate title
        if not validate_title(title):

            log_failure(
                "Invalid title",
                user_id
            )

            return error_response(
                "Invalid title: title must contain between 1 and 100 characters",
                400
            )

        title = title.strip()

        # Generate timestamps
        current_time = datetime.now(timezone.utc)

        # Create conversation document
        conversation = {
            "user_id": user_id,
            "title": title,
            "created_at": current_time,
            "updated_at": current_time,
            "mapping": {}
        }

        # Insert conversation into MongoDB
        result = conversations_collection.insert_one(
            conversation
        )

        if not result.inserted_id:

            log_failure(
                "Conversation creation failure",
                user_id
            )

            return error_response(
                "Conversation creation failed",
                500
            )

        # Retrieve created conversation
        created_conversation = conversations_collection.find_one({
            "_id": result.inserted_id,
            "user_id": user_id
        })

        if not created_conversation:

            log_failure(
                "Conversation creation failure",
                user_id
            )

            return error_response(
                "Conversation creation failed",
                500
            )

        log_success(
            user_id,
            result.inserted_id
        )

        return success_response(
            "Conversation created successfully",
            {
                "conversation": serialize_conversation(
                    created_conversation
                )
            }
        )

    except PyMongoError:

        log_failure(
            "Database creation failure",
            user_id
        )

        return error_response(
            "Conversation creation failed",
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
