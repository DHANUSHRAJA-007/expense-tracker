"""HTML page routes for the Expense Tracker web application."""

from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def dashboard():
    """Render the main dashboard page."""
    return render_template("dashboard.html", active_page="dashboard")


@pages_bp.route("/transactions")
def transactions():
    """Render the transactions management page."""
    return render_template("transactions.html", active_page="transactions")


@pages_bp.route("/categories")
def categories():
    """Render the categories management page."""
    return render_template("categories.html", active_page="categories")


@pages_bp.route("/reports")
def reports():
    """Render the financial reports and CSV export page."""
    return render_template("reports.html", active_page="reports")
