import uuid
from datetime import datetime, timezone

from bson import ObjectId
from flask import Flask, jsonify, request
from flask_cors import CORS
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from common import (
    error_response,
    get_request_data,
    log_failure,
    log_success,
    log_unexpected,
    require_authentication,
    validate_file,
    validate_object_id,
    validate_text
)

app = Flask(__name__)
CORS(app)

MONGO_URI = "mongodb://localhost:27017/"
DATABASE_NAME = "llm_database"

client = MongoClient(MONGO_URI)
db = client[DATABASE_NAME]
conversations_collection = db["conversations"]

# Injecter ici la fonction qui appelle le modèle LLM.
# La fonction doit accepter un prompt (str) et retourner une réponse (str).
app.config["LLM_GENERATOR"] = None


def generate_llm_reply(prompt):
    generator = app.config.get("LLM_GENERATOR")

    if not callable(generator):
        raise RuntimeError("LLM generator is not configured")

    reply = generator(prompt)

    if not isinstance(reply, str) or not reply.strip():
        raise RuntimeError("The LLM returned an empty response")

    return reply.strip()


def create_message(user_id, role, content_type, parts):
    now = datetime.now(timezone.utc)

    return {
        "id": str(uuid.uuid4()),
        "user_id": str(user_id),
        "content": {
            "content_type": content_type,
            "parts": parts
        },
        "author": {
            "role": role,
            "name": None
        },
        "created_at": now,
        "updated_at": now
    }


def prepare_prompt(text, file_data):
    prompt = text.strip()

    if file_data:
        prompt += (
            "\n\nAttached file: "
            + file_data["name"]
            + "\nFile content:\n"
            + file_data["content"]
        )

    return prompt


def get_parent_node(mapping, parent_id):
    if not parent_id:
        return None

    if not isinstance(parent_id, str):
        return None

    parent = mapping.get(parent_id)

    if not isinstance(parent, dict):
        return None

    return parent


def add_mapping_nodes(mapping, parent_id, question, reply):
    question_id = str(uuid.uuid4())
    reply_id = str(uuid.uuid4())

    question_node = {
        "id": question_id,
        "parent": parent_id,
        "children": [reply_id],
        "message": question
    }

    reply_node = {
        "id": reply_id,
        "parent": question_id,
        "children": [],
        "message": reply
    }

    mapping[question_id] = question_node
    mapping[reply_id] = reply_node

    if parent_id:
        mapping[parent_id]["children"].append(question_id)

    return question_id, reply_id


@app.route(
    "/conversations/<conversation_id>/messages",
    methods=["POST"]
)
@require_authentication
def generate_response(conversation_id):
    if not validate_object_id(conversation_id):
        log_failure("Response generation failed", "Invalid conversation ID")
        return error_response("Conversation not found", 404)

    data = get_request_data()
    text = data.get("text")
    file_data = data.get("file")
    parent_id = data.get("parent")

    if not validate_text(text):
        log_failure("Response generation failed", "Empty text")
        return error_response("Text cannot be empty", 400)

    valid_file, validated_file = validate_file(file_data)

    if not valid_file:
        log_failure("Response generation failed", validated_file)
        return error_response(validated_file, 400)

    if parent_id is not None and (
        not isinstance(parent_id, str) or not parent_id.strip()
    ):
        log_failure("Response generation failed", "Invalid parent ID")
        return error_response("Invalid parent ID", 400)

    user_id = ObjectId(request.current_user_id)
    conversation_object_id = ObjectId(conversation_id)

    try:
        conversation = conversations_collection.find_one({
            "_id": conversation_object_id,
            "user_id": user_id
        })

        if conversation is None:
            log_failure(
                "Response generation failed",
                "Conversation not found or does not belong to the user"
            )
            return error_response("Conversation not found", 404)

        mapping = conversation.get("mapping") or {}

        if not isinstance(mapping, dict):
            log_failure("Response generation failed", "Invalid conversation mapping")
            return error_response("Unable to save conversation messages", 500)

        parent = get_parent_node(mapping, parent_id)

        if parent_id and parent is None:
            log_failure("Response generation failed", "Parent message not found")
            return error_response("Parent message not found", 404)

        prompt = prepare_prompt(text, validated_file)

    except PyMongoError as exc:
        log_failure("Conversation lookup failed", exc)
        return error_response("Unable to retrieve conversation", 500)

    try:
        reply_text = generate_llm_reply(prompt)
    except Exception as exc:
        log_failure("LLM generation failed", exc)
        return error_response("Response generation failed", 500)

    try:
        question_parts = [{"type": "text", "text": text.strip()}]

        if validated_file:
            question_parts.append({
                "type": "file",
                "name": validated_file["name"],
                "content": validated_file["content"]
            })

        question_message = create_message(
            user_id,
            "user",
            "text",
            question_parts
        )

        reply_message = create_message(
            user_id,
            "assistant",
            "text",
            [{"type": "text", "text": reply_text}]
        )

        question_id, reply_id = add_mapping_nodes(
            mapping,
            parent_id,
            question_message,
            reply_message
        )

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
            return error_response("Unable to save conversation messages", 500)

        log_success(
            f"Generated response for conversation {conversation_id}, "
            f"user {user_id}"
        )

        return jsonify({
            "message": "Response generated successfully",
            "question_id": question_id,
            "reply_id": reply_id,
            "question": question_message,
            "reply": reply_message
        }), 201

    except PyMongoError as exc:
        log_failure("Conversation save failed", exc)
        return error_response("Unable to save conversation messages", 500)

    except Exception:
        log_unexpected("Unexpected error while saving generated response")
        return error_response("Internal server error", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
