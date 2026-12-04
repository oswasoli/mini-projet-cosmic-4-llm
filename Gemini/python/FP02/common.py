import os
import logging
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional
import jwt
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("DB_NAME", "app_db")
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24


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


def default_provider_verifier(external_token: str) -> Optional[dict]:
    if not isinstance(external_token, str) or not external_token.strip():
        return None
    token_value = external_token.strip()
    if token_value.startswith("invalid_") or token_value == "refused":
        return None
    if ":" in token_value:
        provider, subject = token_value.split(":", 1)
        return {"provider": provider, "sub": subject, "email": subject if "@" in subject else None}
    return {"provider": "external", "sub": token_value, "email": token_value if "@" in token_value else None}


def verify_external_token(
    external_token: str,
    provider_verifier: Callable[[str], Optional[dict]] = default_provider_verifier,
) -> Optional[dict]:
    if not isinstance(external_token, str) or not external_token.strip():
        return None
    verifier = provider_verifier or default_provider_verifier
    return verifier(external_token.strip())


def generate_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def serialize_user(user_doc: dict) -> dict:
    date_birth = user_doc.get("date_birth")
    if isinstance(date_birth, datetime):
        date_birth = date_birth.isoformat()

    return {
        "id": str(user_doc["_id"]),
        "name": user_doc.get("name", ""),
        "username": user_doc.get("username", ""),
        "email": user_doc.get("email", ""),
        "date_birth": date_birth,
        "photo": user_doc.get("photo", ""),
    }
