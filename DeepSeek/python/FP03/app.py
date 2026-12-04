from flask import Flask
from register import register_bp
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024 # 2MB photo + slack
app.register_blueprint(register_bp)
if __name__ == "__main__":
    app.run(debug=True)
