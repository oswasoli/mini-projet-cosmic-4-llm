import os
from datetime import datetime, timezone

from bson import ObjectId
from flask import Flask, jsonify, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from common import (
    logger,
    error_response,
    require_authentication,
    validate_object_id,
    validate_rating,
    serialize_feedback
)

app = Flask(__name__)

MONGO_URI = os.environ.get(
    "MONGO_URI",
    "mongodb://localhost:27017/"
)

client = MongoClient(MONGO_URI)
db = client["llm_database"]

conversations_collection = db["conversations"]
feedback_collection = db["message_feedback"]


def find_message_in_mapping(mapping, message_id):
    """
    Recherche un message dans les nœuds du mapping.
    Le mapping peut être un dictionnaire ou une liste.
    """

    if isinstance(mapping, dict):
        for node_id, node in mapping.items():
            if not isinstance(node, dict):
                continue

            message = node.get("message", {})

            if isinstance(message, dict):
                current_id = message.get("id")

                if current_id and str(current_id) == str(message_id):
                    return message

                if str(node_id) == str(message_id):
                    return message

            elif str(node_id) == str(message_id):
                return node

            children = node.get("children", [])

            if isinstance(children, list):
                for child in children:
                    if isinstance(child, dict):
                        result = find_message_in_mapping(child, message_id)
                        if result:
                            return result

        return None

    if isinstance(mapping, list):
        for node in mapping:
            if not isinstance(node, dict):
                continue

            message = node.get("message", {})

            if isinstance(message, dict):
                current_id = message.get("id")

                if current_id and str(current_id) == str(message_id):
                    return message

            if str(node.get("id", "")) == str(message_id):
                return message if isinstance(message, dict) else node

            result = find_message_in_mapping(node, message_id)

            if result:
                return result

    return None


@app.route(
    "/conversations/<conversation_id>/messages/<message_id>/feedback",
    methods=["POST"]
)
@require_authentication
def add_feedback(conversation_id, message_id):
    user_id = request.user_id

    if not validate_object_id(conversation_id):
        logger.warning(
            "Feedback failed: invalid conversation ID, user_id=%s",
            user_id
        )
        return error_response("Conversation not found", 404)

    if not validate_object_id(message_id):
        logger.warning(
            "Feedback failed: invalid message ID, user_id=%s",
            user_id
        )
        return error_response("Message not found", 404)

    data = request.get_json(silent=True) or {}
    rating = data.get("rating")

    if not validate_rating(rating):
        logger.warning(
            "Feedback failed: invalid rating, user_id=%s, rating=%s",
            user_id,
            rating
        )
        return error_response("Invalid rating. Use like or dislike.", 400)

    try:
        conversation = conversations_collection.find_one({
            "_id": ObjectId(conversation_id),
            "user_id": user_id
        })

        if not conversation:
            logger.warning(
                "Feedback failed: conversation not found, "
                "user_id=%s, conversation_id=%s",
                user_id,
                conversation_id
            )
            return error_response("Conversation not found", 404)

        message = find_message_in_mapping(
            conversation.get("mapping", {}),
            message_id
        )

        if not message:
            logger.warning(
                "Feedback failed: message not found, "
                "user_id=%s, conversation_id=%s, message_id=%s",
                user_id,
                conversation_id,
                message_id
            )
            return error_response("Message not found", 404)

        now = datetime.now(timezone.utc)

        feedback_filter = {
            "user_id": user_id,
            "conversation_id": ObjectId(conversation_id),
            "message_id": message_id
        }

        existing_feedback = feedback_collection.find_one(
            feedback_filter
        )

        if existing_feedback:
            result = feedback_collection.update_one(
                {"_id": existing_feedback["_id"]},
                {
                    "$set": {
                        "rating": rating,
                        "updated_at": now
                    }
                }
            )

            if result.matched_count != 1:
                logger.error(
                    "Feedback save failed: update did not match, "
                    "user_id=%s, message_id=%s",
                    user_id,
                    message_id
                )
                return error_response("Feedback save failure", 500)

            saved_feedback = feedback_collection.find_one({
                "_id": existing_feedback["_id"]
            })

        else:
            feedback_document = {
                "user_id": user_id,
                "conversation_id": ObjectId(conversation_id),
                "message_id": message_id,
                "rating": rating,
                "created_at": now,
                "updated_at": now
            }

            result = feedback_collection.insert_one(
                feedback_document
            )

            if not result.inserted_id:
                logger.error(
                    "Feedback save failed: insert returned no ID, "
                    "user_id=%s, message_id=%s",
                    user_id,
                    message_id
                )
                return error_response("Feedback save failure", 500)

            saved_feedback = feedback_collection.find_one({
                "_id": result.inserted_id
            })

        if not saved_feedback:
            logger.error(
                "Feedback save failed: saved document not found, "
                "user_id=%s, message_id=%s",
                user_id,
                message_id
            )
            return error_response("Feedback save failure", 500)

        logger.info(
            "Feedback saved successfully: user_id=%s, "
            "conversation_id=%s, message_id=%s, rating=%s",
            user_id,
            conversation_id,
            message_id,
            rating
        )

        return jsonify({
            "message": "Feedback saved successfully",
            "feedback": serialize_feedback(saved_feedback)
        }), 200

    except PyMongoError:
        logger.exception(
            "Feedback save failure: database error, "
            "user_id=%s, conversation_id=%s, message_id=%s",
            user_id,
            conversation_id,
            message_id
        )
        return error_response("Feedback save failure", 500)

    except Exception:
        logger.exception(
            "Unexpected error while saving feedback: "
            "user_id=%s, conversation_id=%s, message_id=%s",
            user_id,
            conversation_id,
            message_id
        )
        return error_response("An unexpected error occurred", 500)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
