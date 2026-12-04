import os

from flask import Flask
from flask_pymongo import PyMongo
from flask_cors import CORS

from common import (
    error_response,
    success_response,
    require_authentication,
    serialize_user,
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


@app.route("/account", methods=["GET"])
@require_authentication
def view_account(user_id):

    try:
        # Retrieve only the authenticated user's account
        user = users_collection.find_one({
            "_id": user_id
        })

        if not user:
            log_failure("Account not found")

            return error_response(
                "Account not found",
                404
            )

        # Serialize account without password
        user_data = serialize_user(user)

        log_success(user_id)

        return success_response(
            "Account retrieved successfully",
            {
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
