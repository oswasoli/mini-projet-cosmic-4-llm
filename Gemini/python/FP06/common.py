import os
import re
import logging
from datetime import datetime, date, timezone
from typing import Optional
from bson import ObjectId
from bson.errors import InvalidId
import jwt
from pymongo import MongoClient
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("DB_NAME", "app_db")
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-in-production")
JWT_ALGORITHM = "HS256"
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
            return None, "Photo must be PNG or JPEG"

        photo_file.seek(0, os.SEEK_END)
        size = photo_file.tell()
        photo_file.seek(0)
        if size <= 0 or size > MAX_PHOTO_SIZE_BYTES:
            return None, "Photo must not exceed 2 MB"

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
        return None, "Photo must be PNG or JPEG"

    if len(photo_str.encode("utf-8")) > MAX_PHOTO_SIZE_BYTES:
        return None, "Photo must not exceed 2 MB"

    return photo_str, None


def hash_password(plain_password: str) -> str:
    return generate_password_hash(plain_password)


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
