import os
import re
import uuid
import logging
from datetime import datetime
from typing import Callable, Optional
from bson import ObjectId
from bson.errors import InvalidId
import jwt
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("DB_NAME", "app_db")
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-in-production")
JWT_ALGORITHM = "HS256"

ALLOWED_FILE_EXTENSIONS = {".txt", ".md", ".csv"}
MAX_FILE_CHARS = 20000
ATTACHED_FILE_PATTERN = re.compile(
    r"\[Attached file:\s*([^\]]+)\]\s*\n(.*)", re.DOTALL
)


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def get_db():
    client = MongoClient(MONGO_URI)
    return client[DB_NAME]


def extract_bearer_token(auth_header: Optional[str]) -> Optional[str]:
    if not auth_header or not isinstance(auth_header, str):
        return None
    parts = auth_header.strip().split()
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        return None
    return parts[1].strip()


def decode_bearer_token(auth_header: Optional[str]) -> Optional[str]:
    token = extract_bearer_token(auth_header)
    if not token:
        return None
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id or not isinstance(user_id, str):
            return None
        return user_id.strip()
    except jwt.PyJWTError:
        return None


def parse_object_id(raw_id: str) -> Optional[ObjectId]:
    if not raw_id or not isinstance(raw_id, str):
        return None
    try:
        return ObjectId(raw_id.strip())
    except (InvalidId, TypeError):
        return None


def extract_text_from_message(msg_doc: Optional[dict]) -> Optional[str]:
    if not isinstance(msg_doc, dict):
        return None
    content = msg_doc.get("content")
    if not isinstance(content, dict):
        return None
    parts = content.get("parts")
    if not isinstance(parts, list) or not parts:
        return None
    combined = "".join(str(p) for p in parts if p is not None).strip()
    if not combined:
        return None
    return combined


def validate_stored_question_and_file(question_text: str) -> Optional[str]:
    match = ATTACHED_FILE_PATTERN.search(question_text)
    if not match:
        return None
    file_name = match.group(1).strip()
    file_content = match.group(2)
    ext = os.path.splitext(file_name.lower())[1]
    if ext not in ALLOWED_FILE_EXTENSIONS:
        return "Bad stored file or text"
    if len(file_content) > MAX_FILE_CHARS:
        return "Bad stored file or text"
    return None


def default_llm_client(prompt: str) -> str:
    if not prompt or not isinstance(prompt, str):
        raise ValueError("Empty prompt")
    return f"Regenerated response to: {prompt}"


def invoke_llm(
    prompt: str, llm_callable: Callable[[str], str] = default_llm_client
) -> Optional[str]:
    verifier = llm_callable or default_llm_client
    reply = verifier(prompt)
    if not isinstance(reply, str) or not reply.strip():
        return None
    return reply.strip()


def build_message_doc(
    user_id: str, role: str, author_name: str, text_part: str, timestamp: datetime
) -> dict:
    return {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "content": {
            "content_type": "text",
            "parts": [text_part],
        },
        "author": {
            "role": role,
            "name": author_name,
        },
        "created_at": timestamp,
        "updated_at": timestamp,
    }


def _format_dt(value) -> Optional[str]:
    if isinstance(value, datetime):
        return value.isoformat()
    if value is not None:
        return str(value)
    return None


def serialize_message(msg_doc: Optional[dict]) -> Optional[dict]:
    if not isinstance(msg_doc, dict):
        return None
    content = msg_doc.get("content") if isinstance(msg_doc.get("content"), dict) else {}
    author = msg_doc.get("author") if isinstance(msg_doc.get("author"), dict) else {}
    return {
        "id": str(msg_doc.get("id", msg_doc.get("_id", ""))),
        "user_id": str(msg_doc.get("user_id", "")),
        "content": {
            "content_type": content.get("content_type", "text"),
            "parts": content.get("parts", []),
        },
        "author": {
            "role": author.get("role", ""),
            "name": author.get("name", ""),
        },
        "created_at": _format_dt(msg_doc.get("created_at")),
        "updated_at": _format_dt(msg_doc.get("updated_at")),
    }


def serialize_mapping(raw_mapping) -> dict:
    if not isinstance(raw_mapping, dict):
        return {}
    serialized = {}
    for node_id, node in raw_mapping.items():
        if not isinstance(node, dict):
            continue
        children = node.get("children")
        serialized[str(node_id)] = {
            "id": str(node.get("id", node_id)),
            "parent": str(node["parent"]) if node.get("parent") is not None else None,
            "children": [str(c) for c in children] if isinstance(children, list) else [],
            "message": serialize_message(node.get("message")),
        }
    return serialized


def serialize_conversation(conv_doc: dict) -> dict:
    return {
        "id": str(conv_doc.get("_id", conv_doc.get("id", ""))),
        "user_id": str(conv_doc.get("user_id", "")),
        "title": conv_doc.get("title", ""),
        "created_at": _format_dt(conv_doc.get("created_at")),
        "updated_at": _format_dt(conv_doc.get("updated_at")),
        "mapping": serialize_mapping(conv_doc.get("mapping")),
    }
