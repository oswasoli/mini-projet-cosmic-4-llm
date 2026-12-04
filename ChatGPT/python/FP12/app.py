from flask import Flask, jsonify
from flask_cors import CORS
from bson import ObjectId
from pymongo.errors import PyMongoError

from common import (
    conversations_collection,
    require_authentication,
    validate_object_id,
    serialize_conversation,
    log_success,
    log_failure,
    error_response,
    handle_database_error,
    handle_unexpected_error
)

app = Flask(__name__)
CORS(app)


@app.route("/conversations/<conversation_id>", methods=["GET"])
@require_authentication
def get_conversation(conversation_id):
    if not validate_object_id(conversation_id):
        log_failure(
            "Conversation retrieval failed",
            "Invalid conversation ID"
        )
        return error_response("Conversation not found", 404)

    try:
        user_id = ObjectId(request_user_id())
        conversation_object_id = ObjectId(conversation_id)

        conversation = conversations_collection.find_one({
            "_id": conversation_object_id,
            "user_id": user_id
        })

        if conversation is None:
            log_failure(
                "Conversation retrieval failed",
                "Conversation not found or does not belong to the user"
            )
            return error_response("Conversation not found", 404)

        result = serialize_conversation(conversation)

        log_success(
            f"Conversation {conversation_id} retrieved by user {user_id}"
        )

        return jsonify({"conversation": result}), 200

    except PyMongoError as exc:
        return handle_database_error(exc)

    except Exception:
        return handle_unexpected_error()


def request_user_id():
    from flask import request
    return request.current_user_id


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
