from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash

from common import check_profile, db, public_user, traced

bp = Blueprint("fp03", __name__)

FIELDS = ("email", "password", "date_birth", "name", "username", "photo")


@bp.post("/auth/register")
@traced("Registration")
def register_email():
    data = request.get_json(silent=True) or {}
    error = check_profile(data, FIELDS)
    if error:
        return jsonify({"error": error}), 400
    if data["password"] != data.get("confirm_password"):
        return jsonify({"error": "Password confirmation does not match"}), 400
    if db().users.find_one({"email": data["email"]}):
        return jsonify({"error": "Email already registered"}), 409
    user = {field: data[field] for field in FIELDS}
    user["password"] = generate_password_hash(data["password"])
    result = db().users.insert_one(user)
    if not result.acknowledged:
        return jsonify({"error": "User could not be saved"}), 500
    user["_id"] = result.inserted_id
    return jsonify({"message": "Registration successful",
                    "user": public_user(user)}), 201
