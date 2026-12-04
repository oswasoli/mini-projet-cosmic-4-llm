import os

from flask import Flask, request
from flask_pymongo import PyMongo
from flask_cors import CORS
from pymongo.errors import PyMongoError

from common import (
    error_response,
    success_response,
    require_authentication,
    validate_password,
    verify_password,
    log_success,
    log_failure,
    log_unexpected_error
)


app = Flask(__name__)

CORS(app)

app.config["MONGO_URI"] = os.environ.get(
    "MONGO_URI",
    "mongodb://localhost:27017/llm_database"
)

mongo = PyMongo(app)

users_collection = mongo.db.users


# -------------------------
# Delete account
# -------------------------

@app.route("/account", methods=["DELETE"])
@require_authentication
def delete_account(user_id):

    try:

        # Retrieve only the authenticated user's account
        user = users_collection.find_one({
            "_id": user_id
        })

        if not user:

            log_failure(
                "Account not found",
                user_id
            )

            return error_response(
                "Account not found",
                404
            )

        # Read password from JSON body
        data = request.get_json(silent=True) or {}

        password = data.get("password", "")

        # Validate password field
        if not validate_password(password):

            log_failure(
                "Password is required",
                user_id
            )

            return error_response(
                "Password is required",
                400
            )

        # Verify account password
        if not verify_password(
            password,
            user.get("password")
        ):

            log_failure(
                "Incorrect password",
                user_id
            )

            return error_response(
                "Incorrect password",
                401
            )

        # Delete only the authenticated user's account
        result = users_collection.delete_one({
            "_id": user_id
        })

        if result.deleted_count != 1:

            log_failure(
                "Database delete failure",
                user_id
            )

            return error_response(
                "Database delete failed",
                500
            )

        log_success(user_id)

        return success_response(
            "Account deleted successfully"
        )

    except PyMongoError:

        log_failure(
            "Database delete failure",
            user_id
        )

        return error_response(
            "Database delete failed",
            500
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
