
"""Main entry point for the Personal Expense Tracker Flask application."""

from flask import Flask, jsonify, send_file
from config import Config
from database.db import init_db
from routes.api import api_bp
from routes.pages import pages_bp
import os


def create_app(config_class=Config) -> Flask:
    """Configure Flask application and initialize SQLite."""

    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize database
    init_db(app.config["DATABASE_PATH"])

    # Register blueprints
    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    # Temporary database download route
    @app.route('/download-database')
    def download_database():

        db_path = app.config["DATABASE_PATH"]

        if os.path.exists(db_path):
            return send_file(
                os.path.abspath(db_path),
                as_attachment=True,
                download_name="live_expense_tracker.db"
            )

        return "Database not found", 404

    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({
            "success": False,
            "error": "Resource not found."
        }), 404

    @app.errorhandler(500)
    def handle_server_error(error):
        return jsonify({
            "success": False,
            "error": "An unexpected error occurred."
        }), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
