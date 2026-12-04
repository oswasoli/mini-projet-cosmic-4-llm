from flask import Blueprint, g, jsonify, request
from werkzeug.security import check_password_hash

from common import db, require_auth, traced

bp = Blueprint("fp07", __name__)


@bp.delete("/account")
@traced("Account deletion")
@require_auth
def delete_account():
    data = request.get_json(silent=True) or {}
    user = db().users.find_one({"_id": g.user_id})
    if not user:
        return jsonify({"error": "Account not found"}), 404
    password = str(data.get("password", ""))
    if not check_password_hash(user.get("password") or "", password):
        return jsonify({"error": "Incorrect password"}), 403
    result = db().users.delete_one({"_id": g.user_id})
    if result.deleted_count != 1:
        return jsonify({"error": "Account could not be deleted"}), 500
    return jsonify({"message": "Account deleted"}), 200
