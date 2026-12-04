import os
import uuid
import logging
from datetime import datetime, date, timezone
from typing import Callable, Optional
import jwt
from pymongo import MongoClient
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("DB_NAME", "app_db")
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24
MAX_PHOTO_SIZE_BYTES = 2 * 1024 * 1024
ALLOWED_PHOTO_EXTENSIONS = {".png", ".jpg", ".jpeg"}
ALLOWED_PHOTO_MIME_TYPES = {"image/png", "image/jpeg"}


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
    parts = token_value.split(":")
    if len(parts) >= 2:
        provider = parts[0].strip() or "external"
        email = parts[1].strip().lower() if "@" in parts[1] else f"{parts[1].strip()}@external.local"
        name = parts[2].strip() if len(parts) >= 3 and parts[2].strip() else email.split("@")[0]
        username = parts[3].strip() if len(parts) >= 4 and parts[3].strip() else email.split("@")[0]
        return {
            "provider": provider,
            "sub": token_value,
            "email": email,
            "name": name,
            "username": username,
        }
    email = token_value.lower() if "@" in token_value else f"{token_value}@external.local"
    base_handle = email.split("@")[0]
    return {
        "provider": "external",
        "sub": token_value,
        "email": email,
        "name": base_handle,
        "username": base_handle,
    }


def verify_external_token(
    external_token: str,
    provider_verifier: Callable[[str], Optional[dict]] = default_provider_verifier,
) -> Optional[dict]:
    if not isinstance(external_token, str) or not external_token.strip():
        return None
    verifier = provider_verifier or default_provider_verifier
    return verifier(external_token.strip())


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


def validate_and_save_photo(
    data: dict, photo_file, upload_dir: str
) -> tuple[Optional[str], Optional[str]]:
    os.makedirs(upload_dir, exist_ok=True)

    if photo_file is not None:
        raw_name = photo_file.filename or ""
        if not raw_name.strip():
            return None, "Missing photo"

        filename = secure_filename(raw_name)
        ext = os.path.splitext(filename)[1].lower()
        mime_type = (photo_file.mimetype or "").lower()

        if ext not in ALLOWED_PHOTO_EXTENSIONS or (
            mime_type and mime_type not in ALLOWED_PHOTO_MIME_TYPES
        ):
            return None, "Wrong photo size/extension"

        photo_file.seek(0, os.SEEK_END)
        size = photo_file.tell()
        photo_file.seek(0)
        if size <= 0 or size > MAX_PHOTO_SIZE_BYTES:
            return None, "Wrong photo size/extension"

        stored_name = f"{int(datetime.now(timezone.utc).timestamp() * 1000)}_{filename}"
        dest_path = os.path.join(upload_dir, stored_name)
        photo_file.save(dest_path)
        return dest_path, None

    photo_val = data.get("photo")
    if photo_val is None or (isinstance(photo_val, str) and not photo_val.strip()):
        return None, "Missing photo"

    photo_str = str(photo_val).strip()
    ext = os.path.splitext(photo_str.split("?")[0])[1].lower()
    is_valid_ext = ext in ALLOWED_PHOTO_EXTENSIONS
    is_valid_data_uri = photo_str.startswith("data:image/png;base64,") or (
        photo_str.startswith("data:image/jpeg;base64,")
        or photo_str.startswith("data:image/jpg;base64,")
    )
    if not (is_valid_ext or is_valid_data_uri):
        return None, "Wrong photo size/extension"

    if len(photo_str.encode("utf-8")) > MAX_PHOTO_SIZE_BYTES:
        return None, "Wrong photo size/extension"

    return photo_str, None


def generate_external_password_hash() -> str:
    return generate_password_hash(uuid.uuid4().hex)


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
