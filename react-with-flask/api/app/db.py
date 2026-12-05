"""Database connection pool and password helpers."""

import os
from pathlib import Path

import bcrypt
import psycopg
from dotenv import load_dotenv
from psycopg import OperationalError
from psycopg_pool import ConnectionPool

_env_file = Path(__file__).resolve().parents[2] / ".env"
if _env_file.exists():
    load_dotenv(dotenv_path=_env_file)
else:
    load_dotenv()

VALID_STATUSES = {"not_started", "in_progress", "completed", "archived"}
VALID_PRIORITIES = {"low", "medium", "high", "urgent"}

_pool = None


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


def _ensure_pool():
    global _pool
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        return None
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=db_url,
            min_size=1,
            max_size=10,
            open=True,
            kwargs={"connect_timeout": 5},
        )
    return _pool


class _PooledConnection:
    """Thin wrapper so callers can .close() and return the conn to the pool."""

    def __init__(self, conn, pool):
        self._conn = conn
        self._pool = pool

    def cursor(self, *args, **kwargs):
        return self._conn.cursor(*args, **kwargs)

    def commit(self):
        return self._conn.commit()

    def rollback(self):
        return self._conn.rollback()

    def close(self):
        try:
            self._pool.putconn(self._conn)
        except Exception:
            try:
                self._conn.close()
            except Exception:
                pass

    def __getattr__(self, name):
        return getattr(self._conn, name)


def get_db_connection():
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("Database connection failed: DATABASE_URL is not set")
        return None
    try:
        pool = _ensure_pool()
        if pool is None:
            return None
        return _PooledConnection(pool.getconn(), pool)
    except OperationalError as e:
        print(f"Database connection failed: {e}")
        return None
    except Exception as e:
        # Fall back to a direct connection if the pool cannot start (e.g. tests)
        try:
            return psycopg.connect(db_url)
        except Exception as inner:
            print(f"Database connection failed: {e}; fallback: {inner}")
            return None


def close_pool():
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None
