from flask import Blueprint, current_app, jsonify, request

from common import check_profile, db, public_user, traced

bp = Blueprint("fp04", __name__)


@bp.post("/auth/external/register")
@traced("External registration")
def register_external():
    data = request.get_json(silent=True) or {}
    identity = current_app.config["VERIFY_EXTERNAL"](data.get("external_token"))
    if not identity:
        return jsonify({"error": "External authentication refused"}), 401
    error = check_profile(data, ("date_birth", "photo"))
    if error:
        return jsonify({"error": error}), 400
    if db().users.find_one({"email": identity["email"]}):
        return jsonify({"error": "Email already registered"}), 409
    user = {"email": identity["email"], "name": identity["name"],
            "username": identity["email"].split("@")[0],
            "date_birth": data["date_birth"], "photo": data["photo"]}
    result = db().users.insert_one(user)
    if not result.acknowledged:
        return jsonify({"error": "User could not be saved"}), 500
    user["_id"] = result.inserted_id
    return jsonify({"message": "Registration successful",
                    "user": public_user(user)}), 201
