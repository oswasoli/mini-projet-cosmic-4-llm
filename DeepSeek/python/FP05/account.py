# account.py
import logging
from flask import Blueprint, jsonify
from pymongo import MongoClient
from bson import ObjectId
from common import require_auth, serialize_user
logger = logging.getLogger("app")
account_bp = Blueprint("account", __name__)
client = MongoClient("mongodb://localhost:27017")
db = client["app_db"]
users = db["users"]
@account_bp.route("/account", methods=["GET"])
@require_auth
def get_account(user_id):
    try:
        user = users.find_one({"_id": user_id})
        if not user:
            logger.warning("Account not found for user %s", user_id)
            return jsonify({"error": "Account not found"}), 404
        logger.info("Account retrieved successfully for user %s", user_id)
        return jsonify(serialize_user(user)), 200
    except Exception as exc:
        logger.error("Unexpected error retrieving account for user %s: %s", user_id, exc)
        return jsonify({"error": "Unexpected error"}), 500
