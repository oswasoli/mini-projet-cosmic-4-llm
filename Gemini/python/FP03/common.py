import os
import re
import logging
from datetime import datetime, date, timezone
from typing import Optional
import jwt
from pymongo import MongoClient
from werkzeug.security import generate_password_hash

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("DB_NAME", "app_db")
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24
MAX_PHOTO_SIZE_BYTES = 2 * 1024 * 1024
ALLOWED_PHOTO_EXTENSIONS = {".png", ".jpg", ".jpeg"}
ALLOWED_PHOTO_MIME_TYPES = {"image/png", "image/jpeg"}

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
NAME_REGEX = re.compile(r"^[A-Za-zÀ-ÿ\s'-]{2,100}$")
USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")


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


def is_valid_email(email: str) -> bool:
    return bool(isinstance(email, str) and EMAIL_REGEX.match(email.strip()))


def is_valid_name(name: str) -> bool:
    return bool(isinstance(name, str) and NAME_REGEX.match(name.strip()))


def is_valid_username(username: str) -> bool:
    return bool(isinstance(username, str) and USERNAME_REGEX.match(username.strip()))


def is_strong_password(password: str) -> bool:
    if not isinstance(password, str) or len(password) < 8:
        return False
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    return has_upper and has_lower and has_digit


def parse_past_or_today_birth_date(value) -> Optional[date]:
    if isinstance(value, datetime):
        parsed_date = value.date()
    elif isinstance(value, date):
        parsed_date = value
    elif isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        try:
            if "T" in raw:
                parsed_date = datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
            else:
                parsed_date = date.fromisoformat(raw)
        except ValueError:
            return None
    else:
        return None

    if parsed_date > date.today():
        return None
    return parsed_date


def hash_password(plain_password: str) -> str:
    return generate_password_hash(plain_password)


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
        date_birth = date_birth.date().isoformat()
    elif isinstance(date_birth, date):
        date_birth = date_birth.isoformat()

    return {
        "id": str(user_doc["_id"]),
        "name": user_doc.get("name", ""),
        "username": user_doc.get("username", ""),
        "email": user_doc.get("email", ""),
        "date_birth": date_birth,
        "photo": user_doc.get("photo", ""),
    }
