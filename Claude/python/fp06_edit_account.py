from flask import Blueprint, g, jsonify, request
from werkzeug.security import generate_password_hash

from common import check_profile, db, public_user, require_auth, traced

bp = Blueprint("fp06", __name__)

FIELDS = ("email", "password", "date_birth", "name", "username", "photo")


@bp.put("/account")
@traced("Account edit")
@require_auth
def edit_account():
    data = request.get_json(silent=True) or {}
    user = db().users.find_one({"_id": g.user_id})
    if not user:
        return jsonify({"error": "Account not found"}), 404
    error = check_profile(data, FIELDS)
    if error:
        return jsonify({"error": error}), 400
    if data["password"] != data.get("confirm_password"):
        return jsonify({"error": "Password confirmation does not match"}), 400
    other = db().users.find_one({"email": data["email"]})
    if other and other["_id"] != g.user_id:
        return jsonify({"error": "Email already registered"}), 409
    changes = {field: data[field] for field in FIELDS}
    changes["password"] = generate_password_hash(data["password"])
    result = db().users.update_one({"_id": g.user_id}, {"$set": changes})
    if result.matched_count != 1:
        return jsonify({"error": "Account could not be updated"}), 500
    return jsonify({"message": "Account updated",
                    "user": public_user({**user, **changes})}), 200
