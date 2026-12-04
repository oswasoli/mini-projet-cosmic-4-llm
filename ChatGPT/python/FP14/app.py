import os
import uuid
from datetime import datetime, timezone

from bson import ObjectId
from flask import Flask, jsonify, request
from flask_cors import CORS
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from common import (
    error_response,
    log_failure,
    log_success,
    log_unexpected,
    require_authentication,
    validate_object_id,
    validate_stored_file
)

app = Flask(__name__)
CORS(app)

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
DATABASE_NAME = os.environ.get("DATABASE_NAME", "llm_database")

client = MongoClient(MONGO_URI)
db = client[DATABASE_NAME]
conversations_collection = db["conversations"]

# Injecter une fonction qui reçoit le prompt et retourne une réponse textuelle.
app.config["LLM_GENERATOR"] = None


def generate_llm_reply(prompt):
    generator = app.config.get("LLM_GENERATOR")

    if not callable(generator):
        raise RuntimeError("LLM generator is not configured")

    reply = generator(prompt)

    if not isinstance(reply, str) or not reply.strip():
        raise RuntimeError("The LLM returned an empty response")

    return reply.strip()


def find_mapping_message(mapping, message_id):
    if not isinstance(mapping, dict):
        return None

    node = mapping.get(message_id)

    if not isinstance(node, dict):
        return None

    return node


def extract_question(message):
    if not isinstance(message, dict):
        return None, "Stored question is invalid"

    if message.get("author", {}).get("role") != "user":
        return None, "The selected message is not a user question"

    content = message.get("content")

    if not isinstance(content, dict):
        return None, "Stored question content is invalid"

    parts = content.get("parts")

    if not isinstance(parts, list) or not parts:
        return None, "Stored question text is missing"

    text_parts = []
    file_parts = []

    for part in parts:
        if isinstance(part, str):
            text_parts.append(part)
            continue

        if not isinstance(part, dict):
            return None, "Stored question part is invalid"

        part_type = part.get("type")

        if part_type == "text":
            value = part.get("text")

            if not isinstance(value, str):
                return None, "Stored question text is invalid"

            text_parts.append(value)

        elif part_type == "file":
            valid, error = validate_stored_file(part)

            if not valid:
                return None, error

            file_parts.append(part)

        else:
            return None, "Unsupported stored question content"

    question_text = "\n".join(
        value for value in text_parts if value.strip()
    ).strip()

    if not question_text:
        return None, "Stored question text is empty"

    prompt = question_text

    for file_data in file_parts:
        prompt += (
            "\n\nAttached file: "
            + file_data["name"]
            + "\nFile content:\n"
            + file_data["content"]
        )

    return prompt, None


def create_reply_message(user_id, reply_text):
    now = datetime.now(timezone.utc)

    return {
        "id": str(uuid.uuid4()),
        "user_id": str(user_id),
        "content": {
            "content_type": "text",
            "parts": [
                {
                    "type": "text",
                    "text": reply_text
                }
            ]
        },
        "author": {
            "role": "assistant",
            "name": None
        },
        "created_at": now,
        "updated_at": now
    }


def add_reply_node(mapping, question_id, reply_message):
    reply_id = reply_message["id"]

    question_node = mapping[question_id]
    children = question_node.get("children", [])

    if not isinstance(children, list):
        raise ValueError("Invalid question children list")

    question_node["children"] = children + [reply_id]

    mapping[reply_id] = {
        "id": reply_id,
        "parent": question_id,
        "children": [],
        "message": reply_message
    }

    return reply_id


@app.route(
    "/conversations/<conversation_id>/messages/<message_id>/regenerate",
    methods=["POST"]
)
@require_authentication
def regenerate_response(conversation_id, message_id):
    if not validate_object_id(conversation_id):
        log_failure("Regeneration failed", "Invalid conversation ID")
        return error_response("Conversation not found", 404)

    if not isinstance(message_id, str) or not message_id.strip():
        log_failure("Regeneration failed", "Invalid message ID")
        return error_response("Message not found", 404)

    user_id = ObjectId(request.current_user_id)
    conversation_object_id = ObjectId(conversation_id)

    try:
        conversation = conversations_collection.find_one({
            "_id": conversation_object_id,
            "user_id": user_id
        })

        if conversation is None:
            log_failure(
                "Regeneration failed",
                "Conversation not found or does not belong to the user"
            )
            return error_response("Conversation not found", 404)

        mapping = conversation.get("mapping") or {}

        if not isinstance(mapping, dict):
            log_failure("Regeneration failed", "Invalid conversation mapping")
            return error_response("Unable to read conversation messages", 500)

        question_node = find_mapping_message(mapping, message_id)

        if question_node is None:
            log_failure("Regeneration failed", "Question message not found")
            return error_response("Message not found", 404)

        question_message = question_node.get("message")
        prompt, validation_error = extract_question(question_message)

        if validation_error:
            log_failure("Regeneration failed", validation_error)
            return error_response(validation_error, 400)

    except PyMongoError as exc:
        log_failure("Conversation lookup failed", exc)
        return error_response("Unable to retrieve conversation", 500)

    try:
        reply_text = generate_llm_reply(prompt)
    except Exception as exc:
        log_failure("LLM regeneration failed", exc)
        return error_response("Response generation failed", 500)

    try:
        reply_message = create_reply_message(user_id, reply_text)
        reply_id = add_reply_node(mapping, message_id, reply_message)

        now = datetime.now(timezone.utc)

        result = conversations_collection.update_one(
            {
                "_id": conversation_object_id,
                "user_id": user_id
            },
            {
                "$set": {
                    "mapping": mapping,
                    "updated_at": now
                }
            }
        )

        if result.matched_count != 1:
            log_failure("Conversation save failed", "Conversation no longer exists")
            return error_response("Conversation not found", 404)

        if result.modified_count != 1:
            log_failure("Conversation save failed", "Mapping was not modified")
            return error_response("Unable to save regenerated response", 500)

        log_success(
            f"Regenerated response {reply_id} for question {message_id} "
            f"in conversation {conversation_id}, user {user_id}"
        )

        return jsonify({
            "message": "Response regenerated successfully",
            "question_id": message_id,
            "reply_id": reply_id,
            "reply": reply_message
        }), 201

    except PyMongoError as exc:
        log_failure("Conversation save failed", exc)
        return error_response("Unable to save regenerated response", 500)

    except Exception:
        log_unexpected("Unexpected error while saving regenerated response")
        return error_response("Internal server error", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
