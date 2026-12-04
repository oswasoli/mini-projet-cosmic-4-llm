# conversations.py
from flask import Blueprint, current_app
from common import (
    ApiError,
    authenticate_user,
    error_handler,
    log_failure,
    log_success,
    parse_object_id,
    serialize_conversation,
    )
bp = Blueprint("conversations", __name__)
def get_collection():
    return current_app.config["CONVERSATIONS_COLLECTION"]
@bp.get("/conversations/<conversation_id>")
@error_handler
def get_conversation(conversation_id):
    user_id = authenticate_user()
    conversation_oid = parse_object_id(conversation_id, "conversation id")
    try:
        conversation = get_collection().find_one(
            {"_id": conversation_oid, "user_id": user_id}
            )
    except Exception as exc: # noqa: BLE001
        log_failure("get_conversation", "database_error", user_id=user_id,
            conversation_id=conversation_id)
        raise ApiError("Unable to load conversation", status=500, code="db_error") from exc
    if conversation is None:
        log_failure("get_conversation", "not_found", user_id=user_id, conversation_id=conversation_id)
        raise ApiError("Conversation not found", status=404, code="not_found")
    payload = {"conversation": serialize_conversation(conversation)}
    log_success("get_conversation", user_id=user_id, conversation_id=conversation_id)
    return payload, 200
