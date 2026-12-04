from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash

from common import check_email, db, make_token, public_user, traced

bp = Blueprint("fp01", __name__)


@bp.post("/auth/login")
@traced("User login")
def login_email():
    data = request.get_json(silent=True) or {}
    email = data.get("email")
    password = data.get("password")
    if not email:
        return jsonify({"error": "Email is required"}), 400
    if not password:
        return jsonify({"error": "Password is required"}), 400
    if check_email(email):
        return jsonify({"error": "Invalid email address"}), 400
    user = db().users.find_one({"email": email})
    if not user:
        return jsonify({"error": "User not found"}), 404
    if not check_password_hash(user.get("password") or "", password):
        return jsonify({"error": "Incorrect password"}), 401
    return jsonify({"message": "Login successful",
                    "token": make_token(user["_id"]),
                    "user": public_user(user)}), 200
