"""Main entry point for the Personal Expense Tracker Flask application."""

from flask import Flask, jsonify

from config import Config
from database.db import init_db
from routes.api import api_bp
from routes.pages import pages_bp


def create_app(config_class=Config) -> Flask:
    """Application factory that configures Flask, initializes SQLite, and registers blueprints."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure database tables and default categories exist on startup
    init_db(app.config["DATABASE_PATH"])

    # Register page and API blueprints
    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({"success": False, "error": "Resource not found."}), 404

    @app.errorhandler(500)
    def handle_server_error(error):
        return jsonify({"success": False, "error": "An unexpected error occurred."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
