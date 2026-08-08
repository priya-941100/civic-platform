import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from apscheduler.schedulers.background import BackgroundScheduler

from config import Config
from models import db
from routes.auth import auth_bp
from routes.complaints import complaints_bp
from routes.dashboard import dashboard_bp
from routes.officers import officers_bp
from routes.public import public_bp
from ai.escalation import run_escalation_check


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    CORS(app)
    db.init_app(app)
    JWTManager(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(complaints_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(officers_bp)
    app.register_blueprint(public_bp)

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "civic-governance-platform"}), 200

    @app.route("/uploads/<path:filename>", methods=["GET"])
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    with app.app_context():
        db.create_all()

    # AI Escalation Engine: check every 30 minutes for complaints past deadline.
    # (For a demo/dev run this interval is fine; tune down for testing.)
    if os.environ.get("RUN_SCHEDULER", "true").lower() == "true":
        scheduler = BackgroundScheduler()
        scheduler.add_job(func=lambda: run_escalation_check(app), trigger="interval", minutes=30, id="escalation_check")
        scheduler.start()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
