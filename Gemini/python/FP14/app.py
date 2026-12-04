from datetime import datetime, timezone
from typing import Callable, Optional
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    parse_object_id,
    extract_text_from_message,
    validate_stored_question_and_file,
    default_llm_client,
    invoke_llm,
    build_message_doc,
    serialize_message,
    serialize_conversation,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP14_RegenerateResponse")
db = get_db()
conversations_collection = db["conversations"]

llm_client: Callable[[str], str] = default_llm_client


def set_llm_client(client: Callable[[str], str]) -> None:
    global llm_client
    llm_client = client


def get_authenticated_user_id() -> Optional[str]:
    return decode_bearer_token(request.headers.get("Authorization"))


def find_user_conversation(conv_id: str, user_id: str) -> Optional[dict]:
    object_id = parse_object_id(conv_id)
    if object_id:
        doc = conversations_collection.find_one({"_id": object_id})
    else:
        doc = conversations_collection.find_one({"id": conv_id})

    if not doc:
        return None
    if str(doc.get("user_id", "")) != user_id:
        return None
    return doc


def resolve_question_node(
    mapping: dict, target_message_id: str
) -> tuple[Optional[str], Optional[dict]]:
    if not isinstance(mapping, dict) or not target_message_id:
        return None, None

    for node_id, node in mapping.items():
        if not isinstance(node, dict):
            continue
        msg = node.get("message")
        msg_id = str(msg.get("id", "")) if isinstance(msg, dict) else ""
        if str(node_id) == target_message_id or msg_id == target_message_id:
            role = (
                msg.get("author", {}).get("role")
                if isinstance(msg, dict) and isinstance(msg.get("author"), dict)
                else ""
            )
            if role == "user":
                return str(node_id), node
            parent_id = node.get("parent")
            if parent_id and isinstance(mapping.get(parent_id), dict):
                parent_node = mapping[parent_id]
                p_msg = parent_node.get("message")
                p_role = (
                    p_msg.get("author", {}).get("role")
                    if isinstance(p_msg, dict) and isinstance(p_msg.get("author"), dict)
                    else ""
                )
                if p_role == "user":
                    return str(parent_id), parent_node

    return None, None


def attach_new_reply_to_mapping(
    existing_mapping: dict, question_node_id: str, reply_msg: dict
) -> dict:
    updated_mapping = dict(existing_mapping)
    reply_node_id = reply_msg["id"]

    q_node = dict(updated_mapping[question_node_id])
    q_children = list(q_node.get("children") or [])
    if reply_node_id not in q_children:
        q_children.append(reply_node_id)
    q_node["children"] = q_children
    updated_mapping[question_node_id] = q_node

    updated_mapping[reply_node_id] = {
        "id": reply_node_id,
        "parent": question_node_id,
        "children": [],
        "message": reply_msg,
    }

    return updated_mapping


@app.route(
    "/conversations/<conversation_id>/messages/<message_id>/regenerate",
    methods=["POST"],
)
def regenerate_response(conversation_id: str, message_id: str):
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            logger.warning("Regenerate response failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        conv_doc = find_user_conversation(conversation_id, user_id)
        if not conv_doc:
            logger.warning(
                f"Regenerate response failed for user_id='{user_id}', conversation_id='{conversation_id}': Conversation or message not found"
            )
            return jsonify({"error": "Conversation or message not found"}), 404

        mapping = (
            conv_doc.get("mapping")
            if isinstance(conv_doc.get("mapping"), dict)
            else {}
        )
        question_node_id, question_node = resolve_question_node(mapping, message_id)
        if not question_node_id or not question_node:
            logger.warning(
                f"Regenerate response failed for user_id='{user_id}', conversation_id='{conversation_id}', message_id='{message_id}': Conversation or message not found"
            )
            return jsonify({"error": "Conversation or message not found"}), 404

        question_text = extract_text_from_message(question_node.get("message"))
        if not question_text:
            logger.warning(
                f"Regenerate response failed for user_id='{user_id}', conversation_id='{conversation_id}', message_id='{message_id}': Bad stored file or text"
            )
            return jsonify({"error": "Bad stored file or text"}), 400

        file_issue = validate_stored_question_and_file(question_text)
        if file_issue:
            logger.warning(
                f"Regenerate response failed for user_id='{user_id}', conversation_id='{conversation_id}', message_id='{message_id}': {file_issue}"
            )
            return jsonify({"error": file_issue}), 400

        try:
            reply_text = invoke_llm(question_text, llm_client)
        except Exception as llm_exc:
            logger.error(
                f"Regenerate response failed for user_id='{user_id}', conversation_id='{conversation_id}', message_id='{message_id}': Generation failure ({llm_exc})"
            )
            return jsonify({"error": "Generation failure"}), 502

        if not reply_text:
            logger.error(
                f"Regenerate response failed for user_id='{user_id}', conversation_id='{conversation_id}', message_id='{message_id}': Generation failure"
            )
            return jsonify({"error": "Generation failure"}), 502

        now = datetime.now(timezone.utc)
        reply_msg = build_message_doc(user_id, "assistant", "assistant", reply_text, now)
        new_mapping = attach_new_reply_to_mapping(mapping, question_node_id, reply_msg)

        update_result = conversations_collection.update_one(
            {"_id": conv_doc["_id"], "user_id": user_id},
            {"$set": {"mapping": new_mapping, "updated_at": now}},
        )
        if not update_result.acknowledged or update_result.matched_count == 0:
            logger.error(
                f"Regenerate response failed for user_id='{user_id}', conversation_id='{conversation_id}', message_id='{message_id}': Save failure"
            )
            return jsonify({"error": "Save failure"}), 500

        updated_conv = conversations_collection.find_one({"_id": conv_doc["_id"]}) or {
            **conv_doc,
            "mapping": new_mapping,
            "updated_at": now,
        }

        logger.info(
            f"Regenerate response succeeded for user_id='{user_id}', conversation_id='{conversation_id}', message_id='{message_id}'"
        )
        return (
            jsonify(
                {
                    "message": "Response regenerated successfully",
                    "reply": serialize_message(reply_msg),
                    "conversation": serialize_conversation(updated_conv),
                }
            ),
            201,
        )

    except Exception as exc:
        logger.exception(f"Unexpected error while regenerating response: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
