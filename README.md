# FinLedger — Personal Expense Tracker

A complete, beginner-friendly full-stack **Personal Expense Tracker** web application built with **Python Flask**, **SQLite**, **HTML5/CSS3/JavaScript**, **Chart.js**, and **Font Awesome**.

---

## 1. Project Overview

FinLedger helps you record, organize, and analyze your personal income and expenses in real time:

- **Dashboard:** Live KPI cards (Total Income, Total Expenses, Current Balance, Transaction Count), Monthly Income vs. Expense bar chart, Expense Distribution doughnut chart, Recent Transactions table, and Quick Add modal.
- **Transactions:** Full CRUD (Create, Read, Update, Delete with confirmation), instant search, filtering by type, category, and date range, plus sorting by date and amount.
- **Categories:** Pre-seeded default Income and Expense categories, plus the ability to add and delete custom categories.
- **Reports:** Filtered income/expense/net savings totals, visual charts, Monthly Summary table, Category-Wise Expense breakdown with share bars, Date-Wise Transaction History, and one-click **CSV Export**.

---

## 2. Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend** | Python 3.12 + Flask 3.1 | Web server, HTML rendering, REST API |
| **Database** | SQLite (`sqlite3`) | Local relational database with automatic setup |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript | Responsive SaaS-style UI and `fetch()` API calls |
| **Charts** | Chart.js (CDN) | Interactive bar, pie, and doughnut charts |
| **Icons** | Font Awesome 6 (CDN) | Clean financial and UI icons |

---

## 3. Project Folder Structure

```text
expense-tracker/
├── app.py                     # Main Flask application factory & entry point
├── config.py                  # App configuration & SQLite database path
├── requirements.txt           # Python dependencies (Flask)
├── README.md                  # Project documentation
├── data/
│   └── expense_tracker.db     # SQLite database (auto-created on first run)
├── database/
│   ├── __init__.py
│   ├── db.py                  # SQLite connection, schema creation, default seeding
│   └── queries.py             # Parameterized SQL queries for CRUD & reports
├── routes/
│   ├── __init__.py
│   ├── pages.py               # HTML page routes (/, /transactions, /categories, /reports)
│   └── api.py                 # REST API endpoints (/api/*)
├── static/
│   ├── css/
│   │   └── style.css          # Light theme (navy blue & emerald green), responsive layout
│   └── js/
│       ├── app.js             # Shared helpers (fetch wrapper, formatting, toasts, modals)
│       ├── dashboard.js       # Dashboard stats, charts, quick-add transaction
│       ├── transactions.js    # Search, filters, sorting, add/edit/delete transactions
│       ├── categories.js      # List, add, and delete custom categories
│       └── reports.js         # Monthly/category reports, charts, CSV export
├── templates/
│   ├── base.html              # Shared sidebar, topbar, confirmation modal, toast container
│   ├── dashboard.html         # Dashboard page
│   ├── transactions.html      # Transactions page
│   ├── categories.html        # Categories page
│   └── reports.html           # Reports page
└── tests/
    └── test_app.py            # Automated unit & API integration tests
```

---

## 4. Architecture Overview (How It Works)

1. **Startup (`app.py` -> `database/db.py`):** When Flask starts, `init_db()` creates the `data/expense_tracker.db` file (if missing), enables `PRAGMA foreign_keys = ON`, creates the `categories` and `transactions` tables, and seeds the default categories.
2. **Page Routes (`routes/pages.py`):** Serving `/`, `/transactions`, `/categories`, or `/reports` renders the matching Jinja2 HTML template extending `base.html`.
3. **Frontend JavaScript (`static/js/*.js`):** Each page loads its JavaScript file, calls the Flask REST API via `fetch()`, and dynamically updates the DOM and Chart.js charts without full page reloads.
4. **REST API (`routes/api.py` -> `database/queries.py`):** Validates incoming JSON/query parameters, runs parameterized SQL queries (preventing SQL injection), and returns consistent JSON responses (`{"success": true, "data": ...}` or `{"success": false, "error": "..."}`).

---

## 5. Installation & Running on Windows

### Prerequisites
- **Python 3.10+** (tested with Python 3.12)
- `pip` package manager

### Step 1: Open PowerShell in the project folder
```powershell
cd C:\Users\FUTURE\.gemini\antigravity\scratch\expense-tracker
```

### Step 2: (Recommended) Create and activate a virtual environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> **Windows Note:** If `python` launches a bundled Python from another tool (such as MySQL Workbench) and fails with `No module named 'encodings'`, run the Windows Store / Python.org executable directly:
> ```powershell
> & "$env:LOCALAPPDATA\Microsoft\WindowsApps\python.exe" -m venv .venv
> .\.venv\Scripts\Activate.ps1
> ```

### Step 3: Install required dependencies
```powershell
pip install -r requirements.txt
```

### Step 4: Run the application
```powershell
python app.py
```
*(Or without a virtual environment: `& "$env:LOCALAPPDATA\Microsoft\WindowsApps\python.exe" app.py`)*

Open your browser and go to:
**http://127.0.0.1:5000**

### Step 5: Run automated tests
```powershell
python -m unittest discover -s tests -v
```

---

## 6. Database Design (SQLite)

The database is automatically created at `data/expense_tracker.db` on startup.

### `categories` Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Unique category ID |
| `name` | `TEXT NOT NULL` | Category name (unique per type) |
| `type` | `TEXT NOT NULL` | `'income'` or `'expense'` |
| `is_default` | `INTEGER NOT NULL DEFAULT 0` | `1` for built-in defaults, `0` for custom |
| `created_at` | `TEXT NOT NULL` | UTC ISO-8601 creation timestamp |

### `transactions` Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Unique transaction ID |
| `type` | `TEXT NOT NULL` | `'income'` or `'expense'` |
| `amount` | `REAL NOT NULL` | Positive amount (`> 0`) |
| `category` | `TEXT NOT NULL` | Category name snapshot |
| `category_id` | `INTEGER` | Foreign key to `categories(id)` (`ON DELETE SET NULL`) |
| `description` | `TEXT NOT NULL DEFAULT ''` | Optional note |
| `date` | `TEXT NOT NULL` | Transaction date (`YYYY-MM-DD`) |
| `created_at` | `TEXT NOT NULL` | UTC ISO-8601 creation timestamp |
| `updated_at` | `TEXT NOT NULL` | UTC ISO-8601 last update timestamp |

---

## 7. REST API Documentation

All API routes are prefixed with `/api` and return JSON.

### Dashboard & Reports
- **`GET /api/dashboard`**
  Returns summary totals (`total_income`, `total_expenses`, `current_balance`, `transaction_count`), `monthly_comparison`, `expense_by_category`, and `recent_transactions`.
- **`GET /api/reports`**
  Optional query parameters: `month` (`YYYY-MM`), `start_date` (`YYYY-MM-DD`), `end_date` (`YYYY-MM-DD`).
  Returns `totals`, `monthly_summary`, `category_breakdown`, and `transactions`.
- **`GET /api/export`**
  Optional query parameters: `month`, `start_date`, `end_date`, `type`, `category`, `search`.
  Downloads a CSV file (`transactions_export.csv`).

### Transactions
- **`GET /api/transactions`**
  Optional query parameters: `search`, `type`, `category`, `start_date`, `end_date`, `sort_by` (`date` | `amount`), `sort_order` (`asc` | `desc`).
- **`GET /api/transactions/<id>`**
  Fetch a single transaction by ID.
- **`POST /api/transactions`**
  JSON body:
  ```json
  {
    "type": "expense",
    "amount": 45.50,
    "category": "Food",
    "description": "Dinner with friends",
    "date": "2026-12-10"
  }
  ```
- **`PUT /api/transactions/<id>`**
  Update an existing transaction using the same JSON body format.
- **`DELETE /api/transactions/<id>`**
  Delete a transaction by ID.

### Categories
- **`GET /api/categories`**
  Optional query parameter: `type` (`income` | `expense`).
- **`POST /api/categories`**
  JSON body: `{"name": "Subscriptions", "type": "expense"}`.
- **`DELETE /api/categories/<id>`**
  Deletes a custom category (`is_default = 0`). Default categories are protected.

---

## 8. Troubleshooting Common Errors

- **`ModuleNotFoundError: No module named 'flask'`**
  Make sure you ran `pip install -r requirements.txt` using the same Python interpreter you use to run `app.py`.
- **`Fatal Python error: init_fs_encoding` / `No module named 'encodings'`**
  Another program (such as MySQL Workbench) placed an incomplete `python.exe` earlier in your Windows `PATH`. Use `& "$env:LOCALAPPDATA\Microsoft\WindowsApps\python.exe" app.py` or create a virtual environment with that Python executable.
- **`Address already in use` (Port 5000)**
  Another instance of Flask or another service is already using port `5000`. Close the other terminal or change the port in `app.py` (`app.run(port=5001)`).
- **Database locked or corrupted during experiments**
  Stop the server, delete `data/expense_tracker.db`, and restart `app.py`. A fresh database with default categories will be created automatically.
