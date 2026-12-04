import os
import secrets
import string
import logging
from typing import Optional
from bson import ObjectId
from bson.errors import InvalidId
import jwt
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("DB_NAME", "app_db")
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-in-production")
JWT_ALGORITHM = "HS256"
SHARE_BASE_URL = os.getenv("SHARE_BASE_URL", "http://localhost:3000/shared").rstrip("/")
ACRONYM_LENGTH = 8
ACRONYM_ALPHABET = string.ascii_letters + string.digits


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


def generate_acronym(length: int = ACRONYM_LENGTH) -> str:
    return "".join(secrets.choice(ACRONYM_ALPHABET) for _ in range(length))


def build_share_link(acronym: str) -> str:
    return f"{SHARE_BASE_URL}/{acronym}"


def serialize_shared_conversation(shared_doc: dict) -> dict:
    return {
        "id": str(shared_doc.get("_id", shared_doc.get("id", ""))),
        "user_id": str(shared_doc.get("user_id", "")),
        "conversation_id": str(shared_doc.get("conversation_id", "")),
        "link": shared_doc.get("link", ""),
        "acronym": shared_doc.get("acronym", ""),
    }
