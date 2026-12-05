"""PR5: pagination + SECRET_KEY fail-closed (TDD)."""

import os
from unittest.mock import MagicMock, patch

import pytest
from app.api import create_app


@pytest.fixture
def client():
    os.environ.setdefault("SECRET_KEY", "test-secret")
    os.environ.setdefault("FLASK_ENV", "development")
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


class TestPagination:
    @patch("app.db.get_db_connection")
    def test_list_honors_limit_and_offset(self, mock_get_db, client):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_get_db.return_value = mock_conn

        # count then page rows
        mock_cursor.fetchone.return_value = (5,)
        mock_cursor.fetchall.return_value = []

        with client.session_transaction() as sess:
            sess["user_id"] = "user-1"
            sess["username"] = "alva"

        response = client.get("/api/todos?limit=2&offset=1")
        assert response.status_code == 200
        body = response.get_json()
        assert "tasks" in body
        assert body["total"] == 5
        assert body["next_offset"] is None or body["next_offset"] == 3 or body["next_offset"] is None

        # SQL should include LIMIT/OFFSET
        executed = " ".join(str(c.args[0]) for c in mock_cursor.execute.call_args_list)
        assert "LIMIT" in executed.upper()
        assert "OFFSET" in executed.upper()

    @patch("app.db.get_db_connection")
    def test_list_still_requires_auth(self, mock_get_db, client):
        response = client.get("/api/todos?limit=10&offset=0")
        assert response.status_code == 401
        mock_get_db.assert_not_called()

    @patch("app.db.get_db_connection")
    def test_limit_capped_at_100(self, mock_get_db, client):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_get_db.return_value = mock_conn
        mock_cursor.fetchone.return_value = (0,)
        mock_cursor.fetchall.return_value = []

        with client.session_transaction() as sess:
            sess["user_id"] = "user-1"

        response = client.get("/api/todos?limit=999")
        assert response.status_code == 200
        # last execute should use limit 100
        limit_calls = [
            c
            for c in mock_cursor.execute.call_args_list
            if c.args and "LIMIT" in str(c.args[0]).upper()
        ]
        assert limit_calls
        params = limit_calls[-1].args[1]
        assert 100 in params


class TestSecretKey:
    def test_missing_secret_key_fails_outside_development(self, monkeypatch):
        monkeypatch.delenv("SECRET_KEY", raising=False)
        monkeypatch.setenv("FLASK_ENV", "production")
        with pytest.raises(RuntimeError, match="SECRET_KEY"):
            create_app()

    def test_development_allows_default_secret(self, monkeypatch):
        monkeypatch.delenv("SECRET_KEY", raising=False)
        monkeypatch.setenv("FLASK_ENV", "development")
        app = create_app()
        assert app.config["SECRET_KEY"]
