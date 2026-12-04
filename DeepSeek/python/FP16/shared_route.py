# shared_route.py
from flask import Blueprint
from pymongo.errors import PyMongoError
from common import (
    error_response,
    log_failure,
    log_success,
    log_unexpected,
    serialize_conversation,
    serialize_shared,
    success_response,
    validate_acronym,
    )
shared_bp = Blueprint("shared", __name__)
def _find_shared(db, acronym):
    return db.shared_conversations.find_one({"acronym": acronym})
def _find_conversation(db, conversation_id):
    return db.conversations.find_one({"_id": conversation_id})
@shared_bp.route("/shared/<acronym>", methods=["GET"])
def get_shared_conversation(acronym):
    action = "get_shared_conversation"
    clean_acronym = validate_acronym(acronym)
    if clean_acronym is None:
        log_failure(action, "invalid_acronym", f"acronym={acronym!r}")
        return error_response("Invalid shared conversation acronym.", 400)
    try:
        from flask import current_app
        db = current_app.config["DB"]
        shared = _find_shared(db, clean_acronym)
        if shared is None:
            log_failure(action, "shared_link_not_found", f"acronym={clean_acronym}")
            return error_response("Shared conversation link not found.", 404)
        conversation = _find_conversation(db, shared.get("conversation_id"))
        if conversation is None:
            log_failure(
                action,
                "conversation_deleted",
                f"acronym={clean_acronym} conversation_id={shared.get('conversation_id')}",
                )
            return error_response("The shared conversation has been deleted.", 410)
        payload = {
            "shared_conversation": serialize_shared(shared),
            "conversation": serialize_conversation(conversation),
            }
        log_success(action, f"acronym={clean_acronym}")
        return success_response(payload, 200)
    except PyMongoError as exc:
        log_unexpected(action, exc, f"acronym={clean_acronym}")
        return error_response("A database error occurred.", 500)
    except Exception as exc:
        log_unexpected(action, exc, f"acronym={clean_acronym}")
        return error_response("An unexpected error occurred.", 500)
