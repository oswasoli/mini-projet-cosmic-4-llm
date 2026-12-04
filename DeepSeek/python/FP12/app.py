# app.py
from flask import Flask
from common import configure_logging, error_handler
from conversations import bp as conversations_bp
def create_app(mongo_db, token_resolver):
    configure_logging()
    app = Flask(__name__)
    app.config["CONVERSATIONS_COLLECTION"] = mongo_db["conversations"]
    app.config["TOKEN_RESOLVER"] = token_resolver
    app.register_blueprint(conversations_bp)
    app.register_error_handler(Exception, _unhandled)
    return app
def _unhandled(exc):
    return error_handler(lambda: (_ for _ in ()).throw(exc))()
