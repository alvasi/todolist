"""PR1 TDD: password hashing, session logout/me, list auth, create validation, date serialization."""

import bcrypt
from unittest.mock import MagicMock, patch
from datetime import date, datetime, timezone

from app.api import create_app


def _client():
    app = create_app()
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret-key"
    return app.test_client()


def _mock_db(mock_db_connection, fetchone=None, fetchone_side_effect=None, fetchall=None):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_db_connection.return_value = mock_conn
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
    if fetchone_side_effect is not None:
        mock_cursor.fetchone.side_effect = fetchone_side_effect
    elif fetchone is not None:
        mock_cursor.fetchone.return_value = fetchone
    if fetchall is not None:
        mock_cursor.fetchall.return_value = fetchall
    return mock_cursor


class TestPasswordHashing:
    @patch("app.api.get_db_connection")
    def test_register_stores_bcrypt_hash_not_plaintext(self, mock_db):
        client = _client()
        cursor = _mock_db(
            mock_db,
            fetchone_side_effect=[None, ("user-1",), ("team-1",)],
        )

        response = client.post(
            "/api/register",
            json={"username": "alice", "password": "secret123", "alias": "Alice"},
        )
        assert response.status_code == 201

        insert_params = None
        for call in cursor.execute.call_args_list:
            sql = call[0][0]
            if "INSERT INTO users" in sql:
                insert_params = call[0][1]
                break
        assert insert_params is not None
        stored = insert_params[1]
        assert stored != "secret123"
        stored_bytes = stored.encode("utf-8") if isinstance(stored, str) else stored
        assert bcrypt.checkpw(b"secret123", stored_bytes)

    @patch("app.api.get_db_connection")
    def test_login_rejects_wrong_password(self, mock_db):
        client = _client()
        hashed = bcrypt.hashpw(b"right-pass", bcrypt.gensalt()).decode("utf-8")
        _mock_db(
            mock_db,
            fetchone=("u1", "alice", "Alice", "#000000", hashed),
        )
        response = client.post(
            "/api/login",
            json={"username": "alice", "password": "wrong-pass"},
        )
        assert response.status_code == 401

    @patch("app.api.get_db_connection")
    def test_login_upgrades_legacy_plaintext_password(self, mock_db):
        client = _client()
        cursor = _mock_db(
            mock_db,
            fetchone=("u1", "alice", "Alice", "#000000", "legacy-plain"),
        )
        response = client.post(
            "/api/login",
            json={"username": "alice", "password": "legacy-plain"},
        )
        assert response.status_code == 200

        upgraded = False
        for call in cursor.execute.call_args_list:
            sql = call[0][0]
            if "UPDATE users" in sql and "password_hash" in sql:
                new_hash = call[0][1][0]
                assert new_hash != "legacy-plain"
                assert bcrypt.checkpw(b"legacy-plain", new_hash.encode("utf-8"))
                upgraded = True
        assert upgraded


class TestSessionEndpoints:
    @patch("app.api.get_db_connection")
    def test_me_requires_auth(self, mock_db):
        client = _client()
        response = client.get("/api/me")
        assert response.status_code == 401

    @patch("app.api.get_db_connection")
    def test_me_returns_current_user(self, mock_db):
        client = _client()
        hashed = bcrypt.hashpw(b"pw", bcrypt.gensalt()).decode("utf-8")
        _mock_db(mock_db, fetchone=("u1", "alice", "Alice", "#123456", hashed))
        login = client.post("/api/login", json={"username": "alice", "password": "pw"})
        assert login.status_code == 200

        response = client.get("/api/me")
        assert response.status_code == 200
        data = response.get_json()
        assert data["user"]["username"] == "alice"
        assert data["user"]["id"] == "u1"

    @patch("app.api.get_db_connection")
    def test_logout_clears_session(self, mock_db):
        client = _client()
        hashed = bcrypt.hashpw(b"pw", bcrypt.gensalt()).decode("utf-8")
        _mock_db(mock_db, fetchone=("u1", "alice", "Alice", "#000000", hashed))
        assert client.post("/api/login", json={"username": "alice", "password": "pw"}).status_code == 200
        assert client.get("/api/me").status_code == 200

        logout = client.post("/api/logout")
        assert logout.status_code == 200
        assert client.get("/api/me").status_code == 401


class TestTodosAuthAndValidation:
    def test_get_todos_requires_auth(self):
        client = _client()
        response = client.get("/api/todos")
        assert response.status_code == 401

    @patch("app.api.get_db_connection")
    def test_create_rejects_missing_title(self, mock_db):
        app = create_app()
        app.config["TESTING"] = True
        app.config["SECRET_KEY"] = "test-secret-key"
        client = app.test_client()
        with client.session_transaction() as sess:
            sess["user_id"] = "u1"
            sess["username"] = "alice"
            sess["alias"] = "Alice"
            sess["user_colour"] = "#000000"

        response = client.post(
            "/api/todos",
            json={"team_id": "t1", "task_status": "not_started", "task_priority": "medium"},
        )
        assert response.status_code == 400
        assert "title" in response.get_json()["message"].lower()

    @patch("app.api.get_db_connection")
    def test_create_rejects_invalid_status(self, mock_db):
        client = _client()
        with client.session_transaction() as sess:
            sess["user_id"] = "u1"
        response = client.post(
            "/api/todos",
            json={"title": "X", "team_id": "t1", "task_status": "nope", "task_priority": "medium"},
        )
        assert response.status_code == 400

    @patch("app.api.get_db_connection")
    def test_create_rejects_non_member_team(self, mock_db):
        client = _client()
        with client.session_transaction() as sess:
            sess["user_id"] = "u1"
        cursor = _mock_db(mock_db)
        cursor.fetchone.return_value = None  # not a member
        response = client.post(
            "/api/todos",
            json={
                "title": "X",
                "team_id": "foreign-team",
                "task_status": "not_started",
                "task_priority": "medium",
            },
        )
        assert response.status_code == 403

    @patch("app.api.get_db_connection")
    def test_list_serializes_created_and_updated_at(self, mock_db):
        client = _client()
        with client.session_transaction() as sess:
            sess["user_id"] = "u1"

        created = datetime(2024, 1, 1, tzinfo=timezone.utc)
        updated = datetime(2024, 1, 2, tzinfo=timezone.utc)
        due = date(2024, 12, 31)
        row = (
            "task-1",
            "Title",
            "Desc",
            due,
            "not_started",
            "medium",
            False,
            "u1",
            "u1",
            "team-1",
            "Personal",
            created,
            updated,
            "owner",
            2,
        )
        _mock_db(mock_db, fetchall=[row])

        response = client.get("/api/todos")
        assert response.status_code == 200
        task = response.get_json()["tasks"][0]
        assert task["created_at"] == created.isoformat()
        assert task["updated_at"] == updated.isoformat()
        assert task["team_name"] == "Personal"
