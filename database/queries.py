"""Parameterized SQL query functions for transactions, categories, and reports."""

from typing import Any

from database.db import db_session, get_utc_now_iso


def _row_to_dict(row) -> dict[str, Any]:
    """Convert a sqlite3.Row object to a plain dictionary."""
    return dict(row) if row is not None else {}


def _find_category_id(conn, name: str, tx_type: str) -> int | None:
    """Look up the category ID for a given name and transaction type."""
    row = conn.execute(
        "SELECT id FROM categories WHERE LOWER(name) = LOWER(?) AND type = ?;",
        (name.strip(), tx_type),
    ).fetchone()
    return row["id"] if row else None


# ---------------------------------------------------------------------------
# Category Queries
# ---------------------------------------------------------------------------


def get_categories(cat_type: str | None = None, db_path: str | None = None) -> list[dict[str, Any]]:
    """Return all categories, optionally filtered by type ('income' or 'expense')."""
    with db_session(db_path) as conn:
        if cat_type in ("income", "expense"):
            rows = conn.execute(
                """
                SELECT c.id, c.name, c.type, c.is_default, c.created_at,
                       COUNT(t.id) AS transaction_count
                FROM categories c
                LEFT JOIN transactions t ON t.category_id = c.id
                WHERE c.type = ?
                GROUP BY c.id
                ORDER BY c.is_default DESC, c.name ASC;
                """,
                (cat_type,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT c.id, c.name, c.type, c.is_default, c.created_at,
                       COUNT(t.id) AS transaction_count
                FROM categories c
                LEFT JOIN transactions t ON t.category_id = c.id
                GROUP BY c.id
                ORDER BY c.type ASC, c.is_default DESC, c.name ASC;
                """
            ).fetchall()
        return [_row_to_dict(r) for r in rows]


def create_category(name: str, cat_type: str, db_path: str | None = None) -> dict[str, Any]:
    """Create a new custom category and return the created record."""
    clean_name = name.strip()
    now = get_utc_now_iso()
    with db_session(db_path) as conn:
        existing = conn.execute(
            "SELECT id FROM categories WHERE LOWER(name) = LOWER(?) AND type = ?;",
            (clean_name, cat_type),
        ).fetchone()
        if existing:
            raise ValueError(f"Category '{clean_name}' already exists for {cat_type}.")

        cursor = conn.execute(
            """
            INSERT INTO categories (name, type, is_default, created_at)
            VALUES (?, ?, 0, ?);
            """,
            (clean_name, cat_type, now),
        )
        row = conn.execute(
            "SELECT id, name, type, is_default, created_at FROM categories WHERE id = ?;",
            (cursor.lastrowid,),
        ).fetchone()
        return _row_to_dict(row)


def delete_category(category_id: int, db_path: str | None = None) -> bool:
    """Delete a custom category by ID. Raises ValueError for default categories."""
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, is_default FROM categories WHERE id = ?;",
            (category_id,),
        ).fetchone()
        if not row:
            return False
        if row["is_default"] == 1:
            raise ValueError("Default categories cannot be deleted.")

        conn.execute("DELETE FROM categories WHERE id = ?;", (category_id,))
        return True


# ---------------------------------------------------------------------------
# Transaction Queries
# ---------------------------------------------------------------------------


def get_transactions(
    search: str | None = None,
    tx_type: str | None = None,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    sort_by: str = "date",
    sort_order: str = "desc",
    limit: int | None = None,
    db_path: str | None = None,
) -> list[dict[str, Any]]:
    """Query transactions with optional search, filtering, sorting, and limit."""
    clauses = []
    params: list[Any] = []

    if search:
        like_term = f"%{search.strip()}%"
        clauses.append("(description LIKE ? OR category LIKE ?)")
        params.extend([like_term, like_term])

    if tx_type in ("income", "expense"):
        clauses.append("type = ?")
        params.append(tx_type)

    if category:
        clauses.append("LOWER(category) = LOWER(?)")
        params.append(category.strip())

    if start_date:
        clauses.append("date >= ?")
        params.append(start_date)

    if end_date:
        clauses.append("date <= ?")
        params.append(end_date)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    allowed_sort_cols = {"date": "date", "amount": "amount", "created_at": "created_at"}
    order_col = allowed_sort_cols.get(sort_by, "date")
    order_dir = "ASC" if str(sort_order).lower() == "asc" else "DESC"

    limit_sql = ""
    if limit is not None and limit > 0:
        limit_sql = "LIMIT ?"
        params.append(limit)

    sql = f"""
        SELECT id, type, amount, category, category_id, description, date, created_at, updated_at
        FROM transactions
        {where_sql}
        ORDER BY {order_col} {order_dir}, id DESC
        {limit_sql};
    """

    with db_session(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [_row_to_dict(r) for r in rows]


def get_transaction_by_id(transaction_id: int, db_path: str | None = None) -> dict[str, Any] | None:
    """Fetch a single transaction by its ID."""
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, type, amount, category, category_id, description, date, created_at, updated_at
            FROM transactions
            WHERE id = ?;
            """,
            (transaction_id,),
        ).fetchone()
        return _row_to_dict(row) if row else None


def create_transaction(
    tx_type: str,
    amount: float,
    category: str,
    description: str,
    date: str,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Insert a new transaction and return the created record."""
    now = get_utc_now_iso()
    clean_category = category.strip()
    clean_description = description.strip()

    with db_session(db_path) as conn:
        category_id = _find_category_id(conn, clean_category, tx_type)
        cursor = conn.execute(
            """
            INSERT INTO transactions (
                type, amount, category, category_id, description, date, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (tx_type, amount, clean_category, category_id, clean_description, date, now, now),
        )
        row = conn.execute(
            """
            SELECT id, type, amount, category, category_id, description, date, created_at, updated_at
            FROM transactions
            WHERE id = ?;
            """,
            (cursor.lastrowid,),
        ).fetchone()
        return _row_to_dict(row)


def update_transaction(
    transaction_id: int,
    tx_type: str,
    amount: float,
    category: str,
    description: str,
    date: str,
    db_path: str | None = None,
) -> dict[str, Any] | None:
    """Update an existing transaction and return the updated record, or None if not found."""
    now = get_utc_now_iso()
    clean_category = category.strip()
    clean_description = description.strip()

    with db_session(db_path) as conn:
        existing = conn.execute(
            "SELECT id FROM transactions WHERE id = ?;", (transaction_id,)
        ).fetchone()
        if not existing:
            return None

        category_id = _find_category_id(conn, clean_category, tx_type)
        conn.execute(
            """
            UPDATE transactions
            SET type = ?, amount = ?, category = ?, category_id = ?,
                description = ?, date = ?, updated_at = ?
            WHERE id = ?;
            """,
            (
                tx_type,
                amount,
                clean_category,
                category_id,
                clean_description,
                date,
                now,
                transaction_id,
            ),
        )
        row = conn.execute(
            """
            SELECT id, type, amount, category, category_id, description, date, created_at, updated_at
            FROM transactions
            WHERE id = ?;
            """,
            (transaction_id,),
        ).fetchone()
        return _row_to_dict(row)


def delete_transaction(transaction_id: int, db_path: str | None = None) -> bool:
    """Delete a transaction by ID. Returns True if a row was deleted."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM transactions WHERE id = ?;", (transaction_id,)
        )
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Dashboard & Report Queries
# ---------------------------------------------------------------------------


def get_dashboard_stats(db_path: str | None = None) -> dict[str, Any]:
    """Compute summary totals, monthly income vs expense series, category breakdown, and recent items."""
    with db_session(db_path) as conn:
        totals_row = conn.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) AS total_expenses,
                COUNT(*) AS transaction_count
            FROM transactions;
            """
        ).fetchone()

        total_income = round(float(totals_row["total_income"]), 2)
        total_expenses = round(float(totals_row["total_expenses"]), 2)
        balance = round(total_income - total_expenses, 2)
        transaction_count = int(totals_row["transaction_count"])

        monthly_rows = conn.execute(
            """
            SELECT
                substr(date, 1, 7) AS month,
                COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 0) AS income,
                COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) AS expense
            FROM transactions
            GROUP BY substr(date, 1, 7)
            ORDER BY month ASC;
            """
        ).fetchall()

        category_rows = conn.execute(
            """
            SELECT
                category,
                COALESCE(SUM(amount), 0) AS total
            FROM transactions
            WHERE type = 'expense'
            GROUP BY category
            ORDER BY total DESC;
            """
        ).fetchall()

        recent_rows = conn.execute(
            """
            SELECT id, type, amount, category, description, date, created_at
            FROM transactions
            ORDER BY date DESC, id DESC
            LIMIT 6;
            """
        ).fetchall()

        return {
            "summary": {
                "total_income": total_income,
                "total_expenses": total_expenses,
                "current_balance": balance,
                "transaction_count": transaction_count,
            },
            "monthly_comparison": [
                {
                    "month": r["month"],
                    "income": round(float(r["income"]), 2),
                    "expense": round(float(r["expense"]), 2),
                }
                for r in monthly_rows
            ],
            "expense_by_category": [
                {
                    "category": r["category"],
                    "total": round(float(r["total"]), 2),
                }
                for r in category_rows
            ],
            "recent_transactions": [_row_to_dict(r) for r in recent_rows],
        }


def get_reports_data(
    month: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Return monthly income/expense summaries, category breakdown, and date-wise history."""
    clauses = []
    params: list[Any] = []

    if month:
        clauses.append("substr(date, 1, 7) = ?")
        params.append(month)
    if start_date:
        clauses.append("date >= ?")
        params.append(start_date)
    if end_date:
        clauses.append("date <= ?")
        params.append(end_date)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    expense_where = (
        f"WHERE type = 'expense' AND {' AND '.join(clauses)}"
        if clauses
        else "WHERE type = 'expense'"
    )

    with db_session(db_path) as conn:
        monthly_summary_rows = conn.execute(
            f"""
            SELECT
                substr(date, 1, 7) AS month,
                COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) AS total_expense,
                COUNT(*) AS transaction_count
            FROM transactions
            {where_sql}
            GROUP BY substr(date, 1, 7)
            ORDER BY month DESC;
            """,
            params,
        ).fetchall()

        monthly_summary = []
        for r in monthly_summary_rows:
            inc = round(float(r["total_income"]), 2)
            exp = round(float(r["total_expense"]), 2)
            monthly_summary.append(
                {
                    "month": r["month"],
                    "total_income": inc,
                    "total_expense": exp,
                    "net_savings": round(inc - exp, 2),
                    "transaction_count": int(r["transaction_count"]),
                }
            )

        category_rows = conn.execute(
            f"""
            SELECT
                category,
                COALESCE(SUM(amount), 0) AS total,
                COUNT(*) AS count
            FROM transactions
            {expense_where}
            GROUP BY category
            ORDER BY total DESC;
            """,
            params,
        ).fetchall()

        total_exp_all = sum(float(r["total"]) for r in category_rows) or 0.0
        category_breakdown = []
        for r in category_rows:
            total = round(float(r["total"]), 2)
            pct = round((total / total_exp_all) * 100, 1) if total_exp_all > 0 else 0.0
            category_breakdown.append(
                {
                    "category": r["category"],
                    "total": total,
                    "count": int(r["count"]),
                    "percentage": pct,
                }
            )

        history_rows = conn.execute(
            f"""
            SELECT id, type, amount, category, description, date, created_at
            FROM transactions
            {where_sql}
            ORDER BY date DESC, id DESC;
            """,
            params,
        ).fetchall()

        totals_row = conn.execute(
            f"""
            SELECT
                COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) AS total_expense
            FROM transactions
            {where_sql};
            """,
            params,
        ).fetchone()

        total_inc = round(float(totals_row["total_income"]), 2)
        total_exp = round(float(totals_row["total_expense"]), 2)

        return {
            "totals": {
                "total_income": total_inc,
                "total_expense": total_exp,
                "net_balance": round(total_inc - total_exp, 2),
            },
            "monthly_summary": monthly_summary,
            "category_breakdown": category_breakdown,
            "transactions": [_row_to_dict(r) for r in history_rows],
        }
