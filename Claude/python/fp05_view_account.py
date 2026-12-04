from flask import Blueprint, g, jsonify

from common import db, public_user, require_auth, traced

bp = Blueprint("fp05", __name__)


@bp.get("/account")
@traced("Account access")
@require_auth
def view_account():
    user = db().users.find_one({"_id": g.user_id})
    if not user:
        return jsonify({"error": "Account not found"}), 404
    return jsonify({"user": public_user(user)}), 200
