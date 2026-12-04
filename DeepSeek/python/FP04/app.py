import os
from flask import Flask, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from common import (
    init_logging,
    logger,
    verify_external_token,
    parse_birth_date,
    is_valid_extension,
    is_valid_photo_size,
    save_photo,
    message,
    require_json,
    )
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
app = Flask(__name__)
init_logging()
client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
db = client[os.getenv("MONGO_DB", "fp04")]
users = db["users"]
def build_user(payload, birth_date, photo_name):
    return {
        "name": payload.get("name"),
        "username": payload.get("username"),
        "email": payload.get("email"),
        "password": payload.get("password"),
        "date_birth": birth_date,
        "photo": photo_name,
        }
@app.route("/auth/external/register", methods=["POST"])
@require_json
def external_register():
    data = request.get_json(silent=True) or {}
    payload = verify_external_token(data.get("external_token"))
    if payload is None:
        logger.warning("register refused: invalid external token")
        return message("External authentication refused.", error=True, status=401)
    birth_date = parse_birth_date(data.get("date_birth"))
    if birth_date is None:
        logger.warning("register refused: missing or invalid birth date")
        return message("Missing or invalid birth date.", error=True, status=400)
    photo = request.files.get("photo")
    if photo is None or not photo.filename:
        logger.warning("register refused: missing photo")
        return message("Missing photo.", error=True, status=400)
    if not is_valid_extension(photo.filename):
        logger.warning("register refused: wrong photo extension")
        return message("Wrong photo extension.", error=True, status=400)
    if not is_valid_photo_size(photo.stream.read()):
        photo.stream.seek(0)
        logger.warning("register refused: wrong photo size")
        return message("Wrong photo size.", error=True, status=400)
    photo.stream.seek(0)
    email = payload.get("email")
    try:
        if users.find_one({"email": email}):
            logger.warning("register refused: duplicate email %s", email)
            return message("Email already registered.", error=True, status=409)
    except PyMongoError:
        logger.exception("unexpected error while checking duplicate email")
        return message("Unexpected server error.", error=True, status=500)
    try:
        photo_name = save_photo(photo, UPLOAD_DIR)
        result = users.insert_one(build_user(payload, birth_date, photo_name))
    except Exception:
        logger.exception("insert failure")
        return message("Insert failure.", error=True, status=500)
    logger.info("register success: user_id=%s email=%s", result.inserted_id, email)
    return message("Registration successful.", error=False, status=201)
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
