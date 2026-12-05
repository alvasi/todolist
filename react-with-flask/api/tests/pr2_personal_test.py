"""PR2 TDD: personal_team_id on register; create defaults to personal team."""

from unittest.mock import MagicMock, patch

from app.api import create_app


def _client():
    app = create_app()
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret-key"
    return app.test_client()


def _mock_db(mock_db_connection, fetchone_side_effect=None, fetchone=None):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_db_connection.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
    if fetchone_side_effect is not None:
        mock_cursor.fetchone.side_effect = fetchone_side_effect
    elif fetchone is not None:
        mock_cursor.fetchone.return_value = fetchone
    return mock_cursor


class TestPersonalTeam:
    @patch("app.api.get_db_connection")
    def test_register_sets_personal_team_id(self, mock_db):
        client = _client()
        cursor = _mock_db(
            mock_db,
            fetchone_side_effect=[None, ("user-1",), ("team-1",)],
        )
        response = client.post(
            "/api/register",
            json={"username": "bob", "password": "secret123", "alias": "Bob"},
        )
        assert response.status_code == 201

        updated = False
        for call in cursor.execute.call_args_list:
            sql = call[0][0]
            if "UPDATE users" in sql and "personal_team_id" in sql:
                assert call[0][1][0] == "team-1"
                assert call[0][1][1] == "user-1"
                updated = True
        assert updated

    @patch("app.api.get_db_connection")
    def test_create_without_team_id_uses_personal_team(self, mock_db):
        client = _client()
        with client.session_transaction() as sess:
            sess["user_id"] = "u1"
        cursor = _mock_db(
            mock_db,
            fetchone_side_effect=[
                ("personal-team",),  # users.personal_team_id
                (1,),  # membership
                ("task-1",),  # insert task
            ],
        )
        response = client.post(
            "/api/todos",
            json={"title": "Solo task", "task_status": "not_started", "task_priority": "medium"},
        )
        assert response.status_code == 201

        insert_params = None
        for call in cursor.execute.call_args_list:
            sql = call[0][0]
            if "INSERT INTO tasks" in sql:
                insert_params = call[0][1]
                break
        assert insert_params is not None
        # team_id is the 9th value in the insert tuple (0-based index 8)
        assert insert_params[8] == "personal-team"
