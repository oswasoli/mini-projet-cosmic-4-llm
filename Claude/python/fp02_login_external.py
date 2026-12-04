from flask import Blueprint, current_app, jsonify, request

from common import db, make_token, public_user, traced

bp = Blueprint("fp02", __name__)


@bp.post("/auth/external/login")
@traced("External login")
def login_external():
    data = request.get_json(silent=True) or {}
    identity = current_app.config["VERIFY_EXTERNAL"](data.get("external_token"))
    if not identity:
        return jsonify({"error": "External authentication refused"}), 401
    user = db().users.find_one({"email": identity["email"]})
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({"message": "Login successful",
                    "token": make_token(user["_id"]),
                    "user": public_user(user)}), 200
