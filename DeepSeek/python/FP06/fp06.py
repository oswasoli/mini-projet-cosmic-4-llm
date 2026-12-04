# fp06.py
from flask import Blueprint, request, jsonify, g
from pymongo.errors import PyMongoError
from common import (
    auth_required,
    validate_registration_fields,
    log_success,
    log_failure,
    log_unexpected,
    )
fp06_bp = Blueprint("fp06", __name__)
ACTION = "edit_account"
def get_db():
    from app import mongo # app factory exposes mongo
    return mongo.db
@fp06_bp.route("/account", methods=["PUT"])
@auth_required
def edit_account():
    user_id = g.user_id
    data = request.get_json(silent=True) or {}
    errors, parsed = validate_registration_fields(data, require_password=True)
    if errors:
        log_failure(ACTION, user_id, "validation_error")
        return jsonify({"error": "Validation failed", "fields": errors}), 400
    db = get_db()
    users = db.users
    try:
        existing = users.find_one({"_id": user_id})
        if not existing:
            log_failure(ACTION, user_id, "account_not_found")
            return jsonify({"error": "Account not found"}), 404
        duplicate = users.find_one({
            "email": parsed["email"],
            "_id": {"$ne": user_id},
            })
        if duplicate:
            log_failure(ACTION, user_id, "duplicate_email")
            return jsonify({"error": "Email already in use"}), 409
        update_doc = {
            "name": parsed["name"],
            "username": parsed["username"],
            "email": parsed["email"],
            "password": parsed["password"],
            "date_birth": parsed["date_birth"],
            "photo": parsed["photo"],
            }
        result = users.update_one({"_id": user_id}, {"$set": update_doc})
        if result.matched_count != 1:
            log_failure(ACTION, user_id, "database_update_failure")
            return jsonify({"error": "Database update failure"}), 500
    except PyMongoError as exc:
        log_unexpected(ACTION, user_id, exc)
        return jsonify({"error": "Database update failure"}), 500
    except Exception as exc:
        log_unexpected(ACTION, user_id, exc)
        return jsonify({"error": "Unexpected server error"}), 500
    log_success(ACTION, user_id)
    return jsonify({"message": "Account updated successfully"}), 200
