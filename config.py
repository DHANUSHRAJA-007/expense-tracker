"""Application configuration settings for the Personal Expense Tracker."""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")


class Config:
    """Base configuration class."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-expense-tracker-secret-key")
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", os.path.join(DATA_DIR, "expense_tracker.db")
    )
    JSON_SORT_KEYS = False
