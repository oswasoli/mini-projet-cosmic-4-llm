from datetime import datetime, timezone
from typing import Callable, Optional
from flask import Flask, request, jsonify
from flask_cors import CORS
from common import (
    get_db,
    get_logger,
    decode_bearer_token,
    parse_object_id,
    validate_text,
    validate_optional_file,
    default_llm_client,
    invoke_llm,
    build_message_doc,
    serialize_message,
    serialize_conversation,
)

app = Flask(__name__)
CORS(app)

logger = get_logger("FP13_GenerateResponse")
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


def append_qa_to_mapping(
    existing_mapping: dict,
    parent_id: Optional[str],
    question_msg: dict,
    reply_msg: dict,
) -> dict:
    updated_mapping = dict(existing_mapping) if isinstance(existing_mapping, dict) else {}
    q_node_id = question_msg["id"]
    a_node_id = reply_msg["id"]

    resolved_parent = parent_id if parent_id in updated_mapping else None

    if resolved_parent is not None:
        parent_node = dict(updated_mapping[resolved_parent])
        parent_children = list(parent_node.get("children") or [])
        if q_node_id not in parent_children:
            parent_children.append(q_node_id)
        parent_node["children"] = parent_children
        updated_mapping[resolved_parent] = parent_node

    updated_mapping[q_node_id] = {
        "id": q_node_id,
        "parent": resolved_parent,
        "children": [a_node_id],
        "message": question_msg,
    }

    updated_mapping[a_node_id] = {
        "id": a_node_id,
        "parent": q_node_id,
        "children": [],
        "message": reply_msg,
    }

    return updated_mapping


@app.route("/conversations/<conversation_id>/messages", methods=["POST"])
def generate_response(conversation_id: str):
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            logger.warning("Generate response failed: Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        conv_doc = find_user_conversation(conversation_id, user_id)
        if not conv_doc:
            logger.warning(
                f"Generate response failed for user_id='{user_id}', conversation_id='{conversation_id}': Not found"
            )
            return jsonify({"error": "Not found"}), 404

        data = request.get_json(silent=True) or {}
        clean_text = validate_text(data.get("text"))
        if not clean_text:
            logger.warning(
                f"Generate response failed for user_id='{user_id}', conversation_id='{conversation_id}': Empty text"
            )
            return jsonify({"error": "Empty text"}), 400

        file_obj, file_error = validate_optional_file(data.get("file"))
        if file_error:
            logger.warning(
                f"Generate response failed for user_id='{user_id}', conversation_id='{conversation_id}': {file_error}"
            )
            return jsonify({"error": file_error}), 400

        prompt_text = (
            f"{clean_text}\n\n[Attached file: {file_obj['name']}]\n{file_obj['content']}"
            if file_obj
            else clean_text
        )

        try:
            reply_text = invoke_llm(prompt_text, llm_client)
        except Exception as llm_exc:
            logger.error(
                f"Generate response failed for user_id='{user_id}', conversation_id='{conversation_id}': Generation failure ({llm_exc})"
            )
            return jsonify({"error": "Generation failure"}), 502

        if not reply_text:
            logger.error(
                f"Generate response failed for user_id='{user_id}', conversation_id='{conversation_id}': Generation failure"
            )
            return jsonify({"error": "Generation failure"}), 502

        now = datetime.now(timezone.utc)
        question_msg = build_message_doc(user_id, "user", "user", prompt_text, now)
        reply_msg = build_message_doc(user_id, "assistant", "assistant", reply_text, now)

        raw_parent = data.get("parent")
        parent_id = raw_parent.strip() if isinstance(raw_parent, str) and raw_parent.strip() else None
        new_mapping = append_qa_to_mapping(
            conv_doc.get("mapping"), parent_id, question_msg, reply_msg
        )

        update_result = conversations_collection.update_one(
            {"_id": conv_doc["_id"], "user_id": user_id},
            {"$set": {"mapping": new_mapping, "updated_at": now}},
        )
        if not update_result.acknowledged or update_result.matched_count == 0:
            logger.error(
                f"Generate response failed for user_id='{user_id}', conversation_id='{conversation_id}': Save failure"
            )
            return jsonify({"error": "Save failure"}), 500

        updated_conv = conversations_collection.find_one({"_id": conv_doc["_id"]}) or {
            **conv_doc,
            "mapping": new_mapping,
            "updated_at": now,
        }

        logger.info(
            f"Generate response succeeded for user_id='{user_id}', conversation_id='{conversation_id}'"
        )
        return jsonify({
            "message": "Response generated successfully",
            "question": serialize_message(question_msg),
            "reply": serialize_message(reply_msg),
            "conversation": serialize_conversation(updated_conv),
        }), 201

    except Exception as exc:
        logger.exception(f"Unexpected error while generating response: {exc}")
        return jsonify({"error": "An unexpected internal server error occurred"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
