# fp07_delete_account.py
from flask import Blueprint, request, jsonify
from common import users, require_auth, validate_password, logger
from bson import ObjectId
import bcrypt
fp07_bp = Blueprint("fp07", __name__)
@fp07_bp.route("/account", methods=["DELETE"])
@require_auth
def delete_account(user):
    try:
        body = request.get_json(silent=True) or {}
        password, error = validate_password(body.get("password"))
        if error:
            logger.warning("Delete account failure user=%s cause=incorrect password", user["_id"])
            return jsonify({"error": error}), 400
        user_id = user["_id"]
        target = users.find_one({"_id": ObjectId(user_id)})
        if not target:
            logger.warning("Delete account failure user=%s cause=account not found", user_id)
            return jsonify({"error": "Account not found"}), 404
        stored = target.get("password", "")
        if not bcrypt.checkpw(password.encode("utf-8"), stored.encode("utf-8")):
            logger.warning("Delete account failure user=%s cause=incorrect password", user_id)
            return jsonify({"error": "Incorrect password"}), 400
        result = users.delete_one({"_id": ObjectId(user_id)})
        if result.deleted_count != 1:
            logger.error("Delete account failure user=%s cause=database delete failure", user_id)
            return jsonify({"error": "Database delete failure"}), 500
        logger.info("Delete account success user=%s", user_id)
        return jsonify({"message": "Account deleted"}), 200
    except Exception as exc:
        logger.exception("Delete account unexpected error: %s", exc)
        return jsonify({"error": "Unexpected error"}), 500
