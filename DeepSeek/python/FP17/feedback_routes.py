# feedback_routes.py
from flask import Blueprint, request, g
from common import (
    authenticate,
    feedback_collection,
    messages_collection,
    conversations_collection,
    parse_object_id,
    validate_rating,
    utcnow,
    log_success,
    log_failure,
    log_error,
    error_response,
    message_response,
    )
feedback_bp = Blueprint("feedback", __name__)
@feedback_bp.route(
    "/conversations/<conversation_id>/messages/<message_id>/feedback",
    methods=["POST"],
    )
def add_feedback(conversation_id, message_id):
    try:
        user_id, auth_err = authenticate()
        if auth_err:
            log_failure("add_feedback", "authentication_required",
                conversation_id=conversation_id, message_id=message_id)
            return auth_err
        conv_oid = parse_object_id(conversation_id)
        msg_oid = parse_object_id(message_id)
        if not conv_oid or not msg_oid:
            log_failure("add_feedback", "invalid_identifier",
                conversation_id=conversation_id, message_id=message_id)
            return error_response("Conversation not found", 404)
        conversation = conversations_collection.find_one(
            {"_id": conv_oid, "user_id": user_id}
            )
        if not conversation:
            log_failure("add_feedback", "conversation_not_found",
                user_id=user_id, conversation_id=conversation_id)
            return error_response("Conversation not found", 404)
        message = messages_collection.find_one(
            {"_id": msg_oid, "conversation_id": conv_oid}
            )
        if not message:
            log_failure("add_feedback", "message_not_found",
                user_id=user_id, message_id=message_id)
            return error_response("Message not found", 404)
        body = request.get_json(silent=True) or {}
        rating = body.get("rating")
        if not validate_rating(rating):
            log_failure("add_feedback", "invalid_rating",
                user_id=user_id, message_id=message_id,
                rating=rating)
            return error_response("Invalid rating", 400)
        now = utcnow()
        existing = feedback_collection.find_one(
            {"user_id": user_id, "message_id": msg_oid}
            )
        try:
            if existing:
                feedback_collection.update_one(
                    {"_id": existing["_id"]},
                    {"$set": {"rating": rating, "updated_at": now}},
                    )
                feedback_id = str(existing["_id"])
                created_at = existing.get("created_at", now)
            else:
                doc = {
                    "user_id": user_id,
                    "conversation_id": conv_oid,
                    "message_id": msg_oid,
                    "rating": rating,
                    "created_at": now,
                    "updated_at": now,
                    }
                result = feedback_collection.insert_one(doc)
                feedback_id = str(result.inserted_id)
                created_at = now
        except Exception as exc:
            log_failure("add_feedback", "save_failure",
                user_id=user_id, message_id=message_id,
                error=str(exc))
            return error_response("Failed to save feedback", 500)
        payload = {
            "id": feedback_id,
            "user_id": user_id,
            "conversation_id": str(conv_oid),
            "message_id": str(msg_oid),
            "rating": rating,
            "created_at": created_at.isoformat(),
            "updated_at": now.isoformat(),
            }
        log_success("add_feedback", user_id=user_id,
            message_id=message_id, rating=rating)
        return message_response(payload, 200)
    except Exception as exc:
        log_error("add_feedback", exc,
            conversation_id=conversation_id, message_id=message_id)
        return error_response("Internal server error", 500)
