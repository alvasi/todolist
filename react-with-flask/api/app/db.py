"""Database connection and password helpers."""

import os
from pathlib import Path

import bcrypt
import psycopg
from dotenv import load_dotenv
from psycopg import OperationalError

_env_file = Path(__file__).resolve().parents[2] / ".env"
if _env_file.exists():
    load_dotenv(dotenv_path=_env_file)
else:
    load_dotenv()

VALID_STATUSES = {"not_started", "in_progress", "completed", "archived"}
VALID_PRIORITIES = {"low", "medium", "high", "urgent"}


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    if not password_hash:
        return False
    if not password_hash.startswith("$2"):
        return password == password_hash
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def looks_like_bcrypt(password_hash: str) -> bool:
    return bool(password_hash) and password_hash.startswith("$2")


def get_db_connection():
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("Database connection failed: DATABASE_URL is not set")
        return None
    try:
        return psycopg.connect(db_url)
    except OperationalError as e:
        print(f"Database connection failed: {e}")
        return None
    except (TypeError, AttributeError) as e:
        print(f"Database connection failed: {e}")
        return None
