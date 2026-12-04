# common.py
import logging
from functools import wraps
from flask import request, jsonify
from pymongo import MongoClient
import os
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
client = MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"))
db = client[os.environ.get("MONGO_DB", "app")]
users = db["users"]
tokens = db["tokens"]
def get_user_from_token():
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None, "Authentication required"
    token = auth[7:].strip()
    if not token:
        return None, "Authentication required"
    record = tokens.find_one({"token": token})
    if not record:
        return None, "Authentication required"
    user = users.find_one({"_id": record["user_id"]})
    if not user:
        return None, "Authentication required"
    return user, None
def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user, error = get_user_from_token()
        if error:
            logger.warning("Auth failure: %s", error)
            return jsonify({"error": error}), 401
        return fn(user, *args, **kwargs)
    return wrapper
def validate_password(value):
    if not isinstance(value, str) or not value:
        return None, "Incorrect password"
    return value, None
