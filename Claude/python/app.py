"""Application factory: wires the 17 functional processes and enables the logs."""
import importlib
import logging

from flask import Flask

MODULES = (
    "fp01_login_email", "fp02_login_external", "fp03_register_email",
    "fp04_register_external", "fp05_view_account", "fp06_edit_account",
    "fp07_delete_account", "fp08_history", "fp09_create", "fp10_rename", "fp11_delete",
    "fp12_get", "fp13_generate", "fp14_regenerate", "fp15_share", "fp16_get_shared",
    "fp17_feedback",
)


def create_app(db, secret_key, llm, verify_external):
    """db: pymongo database; llm(parts) -> str; verify_external(token) -> dict or None."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    app = Flask(__name__)
    app.config.update(DB=db, SECRET_KEY=secret_key, LLM=llm, VERIFY_EXTERNAL=verify_external)
    for name in MODULES:
        app.register_blueprint(importlib.import_module(name).bp)
    return app
