"""PR3 characterization: create_app + key routes stay registered after split."""

from app.api import create_app, get_db_connection
from app.db import get_db_connection as db_get_db_connection


def test_create_app_registers_expected_routes():
    app = create_app()
    rules = {rule.rule for rule in app.url_map.iter_rules()}
    for path in (
        "/api/register",
        "/api/login",
        "/api/logout",
        "/api/me",
        "/api/todos",
        "/api/teams",
        "/todos",
        "/teams",
    ):
        assert path in rules, f"missing route {path}"


def test_get_db_connection_reexported_from_api():
    assert get_db_connection is db_get_db_connection


def test_blueprint_modules_importable():
    from app import auth, tasks, teams, db  # noqa: F401

    assert hasattr(auth, "bp")
    assert hasattr(tasks, "bp")
    assert hasattr(teams, "bp")
    assert callable(db.get_db_connection)
