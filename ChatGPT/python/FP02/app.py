import os

from flask import Flask, request
from flask_pymongo import PyMongo
from flask_cors import CORS

from common import (
    generate_token,
    error_response,
    success_response,
    log_success,
    log_failure,
    log_unexpected_error,
    serialize_user
)


app = Flask(__name__)

CORS(app)

app.config["MONGO_URI"] = os.environ.get(
    "MONGO_URI",
    "mongodb://localhost:27017/llm_database"
)

mongo = PyMongo(app)

users_collection = mongo.db.users


# External provider token verifier.
# Replace this implementation with the real provider SDK/API verification.
def verify_external_token(external_token):
    raise NotImplementedError(
        "Configure the external provider token verifier"
    )


@app.route("/auth/external/login", methods=["POST"])
def external_login():

    try:
        data = request.get_json(silent=True) or {}

        external_token = data.get("external_token")

        if not external_token:
            log_failure("Missing external token")
            return error_response(
                "External token is required",
                400
            )

        # Verify the token with the external provider
        try:
            provider_user = verify_external_token(external_token)
        except Exception:
            log_failure("External authentication refused")
            return error_response(
                "External authentication refused",
                401
            )

        if not provider_user or not provider_user.get("email"):
            log_failure("External authentication refused")
            return error_response(
                "External authentication refused",
                401
            )

        email = provider_user["email"].lower().strip()

        # Find existing user
        user = users_collection.find_one({
            "email": email
        })

        if not user:
            log_failure("User not found")
            return error_response(
                "User not found",
                404
            )

        # Generate application JWT
        token = generate_token(user["_id"])

        user_data = serialize_user(user)

        log_success(user["_id"])

        return success_response(
            "External login successful",
            {
                "token": token,
                "user": user_data
            }
        )

    except Exception:
        log_unexpected_error()

        return error_response(
            "Internal server error",
            500
        )


if __name__ == "__main__":
    app.run(
        debug=True,
        port=5000
    )
