# common.py
import logging
from functools import wraps
from flask import request, jsonify
logger = logging.getLogger("shared_conversation")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
def log_success(action, detail=""):
    logger.info("SUCCESS action=%s %s", action, detail)
def log_failure(action, cause, detail=""):
    logger.warning("FAILURE action=%s cause=%s %s", action, cause, detail)
def log_unexpected(action, exc, detail=""):
    logger.exception("UNEXPECTED action=%s error=%s %s", action, exc, detail)
def validate_acronym(acronym):
    if not acronym or not isinstance(acronym, str):
        return None
    acronym = acronym.strip()
    if not (1 <= len(acronym) <= 64):
        return None
    if not all(c.isalnum() or c in "-_" for c in acronym):
        return None
    return acronym
def get_json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}
def serialize_message(msg):
    if not msg:
        return None
    content = msg.get("content") or {}
    author = msg.get("author") or {}
    return {
        "id": str(msg.get("_id", msg.get("id", ""))),
        "user_id": msg.get("user_id"),
        "content": {
        "content_type": content.get("content_type"),
        "parts": content.get("parts", []),
        },
        "author": {
        "role": author.get("role"),
        "name": author.get("name"),
        },
        "created_at": msg.get("created_at"),
        "updated_at": msg.get("updated_at"),
        }
def serialize_mapping(mapping):
    if not mapping:
        return None
    return {
        "id": str(mapping.get("_id", mapping.get("id", ""))),
        "parent": mapping.get("parent"),
        "children": mapping.get("children", []),
        "message": serialize_message(mapping.get("message")),
        }
def serialize_conversation(conv):
    if not conv:
        return None
    mapping = conv.get("mapping") or {}
    serialized_mapping = {}
    if isinstance(mapping, dict):
        for key, value in mapping.items():
            serialized_mapping[key] = serialize_mapping(value)
    return {
        "id": str(conv.get("_id", conv.get("id", ""))),
        "user_id": conv.get("user_id"),
        "title": conv.get("title"),
        "created_at": conv.get("created_at"),
        "updated_at": conv.get("updated_at"),
        "mapping": serialized_mapping,
        }
def serialize_shared(shared):
    if not shared:
        return None
    return {
        "id": str(shared.get("_id", shared.get("id", ""))),
        "user_id": shared.get("user_id"),
        "conversation_id": shared.get("conversation_id"),
        "link": shared.get("link"),
        "acronym": shared.get("acronym"),
        }
def error_response(message, status_code):
    return jsonify({"error": {"message": message}}), status_code
def success_response(data, status_code=200):
    return jsonify(data), status_code
