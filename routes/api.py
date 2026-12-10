"""REST API endpoints for transactions, categories, dashboard stats, and reports."""

import csv
import io
import math
from datetime import datetime

from flask import Blueprint, Response, current_app, jsonify, request

from database import queries

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _json_ok(data=None, message: str | None = None, status: int = 200):
    """Build a consistent success JSON response."""
    payload = {"success": True}
    if data is not None:
        payload["data"] = data
    if message:
        payload["message"] = message
    return jsonify(payload), status


def _json_err(message: str, status: int = 400):
    """Build a consistent error JSON response without leaking internal details."""
    return jsonify({"success": False, "error": message}), status


def _validate_date_str(value: str | None, field_name: str = "date") -> str:
    """Validate an ISO YYYY-MM-DD date string."""
    if not value or not isinstance(value, str):
        raise ValueError(f"{field_name} is required in YYYY-MM-DD format.")
    clean = value.strip()
    try:
        datetime.strptime(clean, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"Invalid {field_name}. Expected YYYY-MM-DD.") from exc
    return clean


def _validate_transaction_payload(payload: dict) -> dict:
    """Validate and normalize incoming transaction JSON payload."""
    if not isinstance(payload, dict):
        raise ValueError("Invalid JSON request body.")

    tx_type = str(payload.get("type", "")).strip().lower()
    if tx_type not in ("income", "expense"):
        raise ValueError("Transaction type must be 'income' or 'expense'.")

    raw_amount = payload.get("amount")
    try:
        amount = float(raw_amount)
    except (TypeError, ValueError) as exc:
        raise ValueError("Amount must be a valid number.") from exc

    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    amount = round(amount, 2)

    category = str(payload.get("category", "")).strip()
    if not category:
        raise ValueError("Category is required.")
    if len(category) > 60:
        raise ValueError("Category name cannot exceed 60 characters.")

    description = str(payload.get("description", "") or "").strip()
    if len(description) > 250:
        raise ValueError("Description cannot exceed 250 characters.")

    date_str = _validate_date_str(payload.get("date"), "date")

    return {
        "tx_type": tx_type,
        "amount": amount,
        "category": category,
        "description": description,
        "date": date_str,
    }


def _db_path() -> str:
    """Return configured database path from Flask app config."""
    return current_app.config["DATABASE_PATH"]


# ---------------------------------------------------------------------------
# Dashboard & Reports Endpoints
# ---------------------------------------------------------------------------


@api_bp.route("/dashboard", methods=["GET"])
def dashboard_stats():
    """Return live dashboard statistics, chart series, and recent transactions."""
    try:
        stats = queries.get_dashboard_stats(db_path=_db_path())
        return _json_ok(data=stats)
    except Exception:
        current_app.logger.exception("Failed to load dashboard statistics.")
        return _json_err("Unable to load dashboard statistics.", 500)


@api_bp.route("/reports", methods=["GET"])
def reports_summary():
    """Return monthly income/expense summaries, category breakdown, and history."""
    try:
        month = request.args.get("month", "").strip() or None
        start_date = request.args.get("start_date", "").strip() or None
        end_date = request.args.get("end_date", "").strip() or None

        if month:
            try:
                datetime.strptime(month, "%Y-%m")
            except ValueError:
                return _json_err("Invalid month format. Expected YYYY-MM.", 400)
        if start_date:
            _validate_date_str(start_date, "start_date")
        if end_date:
            _validate_date_str(end_date, "end_date")
        if start_date and end_date and start_date > end_date:
            return _json_err("Start date cannot be after end date.", 400)

        data = queries.get_reports_data(
            month=month,
            start_date=start_date,
            end_date=end_date,
            db_path=_db_path(),
        )
        return _json_ok(data=data)
    except ValueError as exc:
        return _json_err(str(exc), 400)
    except Exception:
        current_app.logger.exception("Failed to generate report.")
        return _json_err("Unable to generate report.", 500)


# ---------------------------------------------------------------------------
# Transactions Endpoints
# ---------------------------------------------------------------------------


@api_bp.route("/transactions", methods=["GET"])
def list_transactions():
    """List transactions with optional search, filters, and sorting."""
    try:
        search = request.args.get("search", "").strip() or None
        tx_type = request.args.get("type", "").strip().lower() or None
        category = request.args.get("category", "").strip() or None
        start_date = request.args.get("start_date", "").strip() or None
        end_date = request.args.get("end_date", "").strip() or None
        sort_by = request.args.get("sort_by", "date").strip().lower()
        sort_order = request.args.get("sort_order", "desc").strip().lower()

        if tx_type and tx_type not in ("income", "expense"):
            return _json_err("Filter type must be 'income' or 'expense'.", 400)
        if start_date:
            _validate_date_str(start_date, "start_date")
        if end_date:
            _validate_date_str(end_date, "end_date")
        if start_date and end_date and start_date > end_date:
            return _json_err("Start date cannot be after end date.", 400)

        rows = queries.get_transactions(
            search=search,
            tx_type=tx_type,
            category=category,
            start_date=start_date,
            end_date=end_date,
            sort_by=sort_by,
            sort_order=sort_order,
            db_path=_db_path(),
        )
        return _json_ok(data=rows)
    except ValueError as exc:
        return _json_err(str(exc), 400)
    except Exception:
        current_app.logger.exception("Failed to list transactions.")
        return _json_err("Unable to fetch transactions.", 500)


@api_bp.route("/transactions/<int:transaction_id>", methods=["GET"])
def get_transaction(transaction_id: int):
    """Fetch a single transaction by ID."""
    try:
        tx = queries.get_transaction_by_id(transaction_id, db_path=_db_path())
        if not tx:
            return _json_err("Transaction not found.", 404)
        return _json_ok(data=tx)
    except Exception:
        current_app.logger.exception("Failed to get transaction %s", transaction_id)
        return _json_err("Unable to retrieve transaction.", 500)


@api_bp.route("/transactions", methods=["POST"])
def add_transaction():
    """Create a new income or expense transaction."""
    try:
        payload = request.get_json(silent=True)
        validated = _validate_transaction_payload(payload)
        created = queries.create_transaction(db_path=_db_path(), **validated)
        return _json_ok(data=created, message="Transaction added successfully.", status=201)
    except ValueError as exc:
        return _json_err(str(exc), 400)
    except Exception:
        current_app.logger.exception("Failed to create transaction.")
        return _json_err("Unable to save transaction.", 500)


@api_bp.route("/transactions/<int:transaction_id>", methods=["PUT"])
def edit_transaction(transaction_id: int):
    """Update an existing transaction by ID."""
    try:
        payload = request.get_json(silent=True)
        validated = _validate_transaction_payload(payload)
        updated = queries.update_transaction(
            transaction_id=transaction_id, db_path=_db_path(), **validated
        )
        if not updated:
            return _json_err("Transaction not found.", 404)
        return _json_ok(data=updated, message="Transaction updated successfully.")
    except ValueError as exc:
        return _json_err(str(exc), 400)
    except Exception:
        current_app.logger.exception("Failed to update transaction %s", transaction_id)
        return _json_err("Unable to update transaction.", 500)


@api_bp.route("/transactions/<int:transaction_id>", methods=["DELETE"])
def remove_transaction(transaction_id: int):
    """Delete a transaction by ID."""
    try:
        deleted = queries.delete_transaction(transaction_id, db_path=_db_path())
        if not deleted:
            return _json_err("Transaction not found.", 404)
        return _json_ok(message="Transaction deleted successfully.")
    except Exception:
        current_app.logger.exception("Failed to delete transaction %s", transaction_id)
        return _json_err("Unable to delete transaction.", 500)


# ---------------------------------------------------------------------------
# Categories Endpoints
# ---------------------------------------------------------------------------


@api_bp.route("/categories", methods=["GET"])
def list_categories():
    """List all categories, optionally filtered by type."""
    try:
        cat_type = request.args.get("type", "").strip().lower() or None
        if cat_type and cat_type not in ("income", "expense"):
            return _json_err("Category type must be 'income' or 'expense'.", 400)
        rows = queries.get_categories(cat_type=cat_type, db_path=_db_path())
        return _json_ok(data=rows)
    except Exception:
        current_app.logger.exception("Failed to fetch categories.")
        return _json_err("Unable to fetch categories.", 500)


@api_bp.route("/categories", methods=["POST"])
def add_category():
    """Create a new custom category."""
    try:
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return _json_err("Invalid JSON request body.", 400)

        name = str(payload.get("name", "")).strip()
        cat_type = str(payload.get("type", "")).strip().lower()

        if not name:
            return _json_err("Category name is required.", 400)
        if len(name) > 50:
            return _json_err("Category name cannot exceed 50 characters.", 400)
        if cat_type not in ("income", "expense"):
            return _json_err("Category type must be 'income' or 'expense'.", 400)

        created = queries.create_category(name=name, cat_type=cat_type, db_path=_db_path())
        return _json_ok(data=created, message="Category created successfully.", status=201)
    except ValueError as exc:
        return _json_err(str(exc), 400)
    except Exception:
        current_app.logger.exception("Failed to create category.")
        return _json_err("Unable to create category.", 500)


@api_bp.route("/categories/<int:category_id>", methods=["DELETE"])
def remove_category(category_id: int):
    """Delete a custom category by ID."""
    try:
        deleted = queries.delete_category(category_id, db_path=_db_path())
        if not deleted:
            return _json_err("Category not found.", 404)
        return _json_ok(message="Category deleted successfully.")
    except ValueError as exc:
        return _json_err(str(exc), 400)
    except Exception:
        current_app.logger.exception("Failed to delete category %s", category_id)
        return _json_err("Unable to delete category.", 500)


# ---------------------------------------------------------------------------
# CSV Export Endpoint
# ---------------------------------------------------------------------------


@api_bp.route("/export", methods=["GET"])
def export_transactions_csv():
    """Export filtered transactions to a downloadable CSV file."""
    try:
        month = request.args.get("month", "").strip() or None
        start_date = request.args.get("start_date", "").strip() or None
        end_date = request.args.get("end_date", "").strip() or None
        tx_type = request.args.get("type", "").strip().lower() or None
        category = request.args.get("category", "").strip() or None
        search = request.args.get("search", "").strip() or None

        if month:
            try:
                datetime.strptime(month, "%Y-%m")
            except ValueError:
                return _json_err("Invalid month format. Expected YYYY-MM.", 400)
            # Expand month into start/end if explicit dates are not set
            if not start_date:
                start_date = f"{month}-01"
            if not end_date:
                end_date = f"{month}-31"

        rows = queries.get_transactions(
            search=search,
            tx_type=tx_type if tx_type in ("income", "expense") else None,
            category=category,
            start_date=start_date,
            end_date=end_date,
            sort_by="date",
            sort_order="desc",
            db_path=_db_path(),
        )

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["ID", "Date", "Type", "Category", "Amount", "Description", "Created At"])
        for row in rows:
            writer.writerow(
                [
                    row["id"],
                    row["date"],
                    row["type"].capitalize(),
                    row["category"],
                    f"{row['amount']:.2f}",
                    row["description"],
                    row["created_at"],
                ]
            )

        csv_content = output.getvalue()
        output.close()

        return Response(
            csv_content,
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": "attachment; filename=transactions_export.csv"
            },
        )
    except Exception:
        current_app.logger.exception("Failed to export transactions CSV.")
        return _json_err("Unable to export transactions.", 500)
