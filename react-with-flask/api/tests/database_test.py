# backend/tests/test_database_connection.py
import pytest
import psycopg
from psycopg import OperationalError
from pathlib import Path
from dotenv import load_dotenv
import os

_env_file = Path(__file__).resolve().parents[1].parent / ".env"
if _env_file.exists():
    load_dotenv(dotenv_path=_env_file)
else:
    load_dotenv()


@pytest.fixture(autouse=True)
def require_database_url():
    if not os.environ.get("DATABASE_URL"):
        pytest.skip("DATABASE_URL not set — skipping live DB integration tests")


class TestDatabaseConnection:
    """Test PostgreSQL database connection with psycopg3"""

    def test_connection_success(self):
        db_url = os.environ.get("DATABASE_URL")

        try:
            conn = psycopg.connect(db_url)

            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                assert result[0] == 1

            conn.close()

        except OperationalError as e:
            pytest.fail(f"Failed to connect to database: {e}")

    def test_tables_exist(self):
        """Test that all required tables exist"""
        db_url = os.environ.get("DATABASE_URL")

        conn = psycopg.connect(db_url)
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public'
                AND tablename NOT LIKE 'alembic%'
                ORDER BY tablename
            """)
            tables = [row[0] for row in cursor.fetchall()]

            expected_tables = {
                "users",
                "teams",
                "team_members",
                "tasks",
                "task_collaborators",
            }

            for table in expected_tables:
                assert table in tables, f"Table '{table}' not found"

            print(f"✓ All tables exist: {expected_tables}")

        conn.close()
