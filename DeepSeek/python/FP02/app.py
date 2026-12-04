# app.py
from flask import Flask, request, jsonify
from pymongo import MongoClient
from bson import ObjectId
from common import (
    serialize_user, generate_token, validate_payload,
    log_success, log_failure, log_error, api_error
    )
app = Flask(__name__)
app.config["JWT_SECRET"] = "change-me"
app.config["JWT_EXP_HOURS"] = 24
app.config["MONGO_URI"] = "mongodb://localhost:27017"
app.config["MONGO_DB"] = "fp02"
client = MongoClient(app.config["MONGO_URI"])
db = client[app.config["MONGO_DB"]]
users = db.users
class ExternalProviderVerifier:
    def verify(self, token):
        raise NotImplementedError
class StubProviderVerifier(ExternalProviderVerifier):
    def verify(self, token):
        if not token or token == "invalid":
            return None
        return {"external_id": token, "email": f"{token}@external.com"}
def get_verifier():
    return app.config.get("PROVIDER_VERIFIER") or StubProviderVerifier()
@app.route("/auth/external/login", methods=["POST"])
def external_login():
    data = request.get_json(silent=True) or {}
    ok, err = validate_payload(data, ["external_token"])
    if not ok:
        log_failure("External login rejected", "invalid_payload", details=err)
        return api_error(err, 400)
    external_token = data["external_token"]
    try:
        verifier = get_verifier()
        identity = verifier.verify(external_token)
    except Exception as e:
        log_error("Provider verification crashed", error=str(e))
        return api_error("External authentication provider unavailable", 502)
    if not identity:
        log_failure("External authentication refused", "provider_refused",
            token_prefix=external_token[:6])
        return api_error("External authentication refused", 401)
    external_id = identity.get("external_id")
    email = identity.get("email")
    try:
        user = users.find_one({"$or": [
            {"external_id": external_id},
            {"email": email},
            ]})
    except Exception as e:
        log_error("Database lookup failed", error=str(e))
        return api_error("Internal server error", 500)
    if not user:
        log_failure("User not found after external auth", "user_not_found",
            external_id=external_id)
        return api_error("User not found", 404)
    try:
        token = generate_token(user["_id"])
    except Exception as e:
        log_error("Token generation failed", error=str(e))
        return api_error("Internal server error", 500)
    log_success("External login succeeded",
        user_id=str(user["_id"]), external_id=external_id)
    return jsonify({"token": token, "user": serialize_user(user)}), 200
if __name__ == "__main__":
    app.run(port=5000, debug=False)
