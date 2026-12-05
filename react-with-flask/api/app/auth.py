"""Auth routes: register, login, logout, me."""

import time

from flask import Blueprint, jsonify, request, session

from .auth_session import (
    clear_current_user,
    get_current_user_id,
    login_required,
    set_current_user,
)
from . import db

bp = Blueprint("auth", __name__)


def create_personal_team(user_id):
    """Create a personal team for the user and add them as an owner."""
    db_connection = db.get_db_connection()
    if db_connection is None:
        print("Database connection failed in create_personal_team")
        return None

    new_team = {
        "team_name": "Personal",
        "team_description": "For your eyes only",
        "is_personal": True,
        "created_by_id": user_id,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    try:
        with db_connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO teams (team_name, team_description, is_personal, created_by_id, created_at)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    new_team["team_name"],
                    new_team["team_description"],
                    new_team["is_personal"],
                    new_team["created_by_id"],
                    new_team["created_at"],
                ),
            )
            db_connection.commit()
            team_id = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO team_members (team_id, user_id, team_role)
                VALUES (%s, %s, %s)
                """,
                (team_id, user_id, "owner"),
            )
            db_connection.commit()
            return team_id
    except Exception as e:
        print(f"Error creating personal team: {e}")
        db_connection.rollback()
        return None
    finally:
        db_connection.close()


def _register_impl():
    if request.is_json:
        data = request.get_json()
        username = data.get("username")
        password = data.get("password")
        alias = data.get("alias")
    else:
        username = request.form.get("username")
        password = request.form.get("password")
        alias = request.form.get("alias")

    if not username or not password:
        return jsonify({"message": "Username and password are required"}), 400

    username = str(username).strip()
    password = str(password)
    if alias is not None:
        alias = str(alias).strip()

    colour = "#000000"
    if not alias:
        alias = username
    new_user = {
        "username": username,
        "password_hash": db.hash_password(password),
        "alias": alias,
        "user_colour": colour,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    db_connection = db.get_db_connection()
    if db_connection is None:
        return jsonify({"message": "Database connection failed"}), 500

    try:
        with db_connection.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM users WHERE username = %s", (new_user["username"],)
            )
            if cursor.fetchone():
                return jsonify({"message": "Username already taken"}), 409

            cursor.execute(
                """
                INSERT INTO users (username, password_hash, alias, user_colour, created_at)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    new_user["username"],
                    new_user["password_hash"],
                    new_user["alias"],
                    new_user["user_colour"],
                    new_user["created_at"],
                ),
            )
            db_connection.commit()
            user_id = cursor.fetchone()[0]
            team_id = create_personal_team(user_id)
            if team_id:
                cursor.execute(
                    "UPDATE users SET personal_team_id = %s WHERE id = %s",
                    (team_id, user_id),
                )
                db_connection.commit()

            return (
                jsonify(
                    {
                        "message": "User registered successfully",
                        "user_id": user_id,
                        "team_id": team_id,
                    }
                ),
                201,
            )
    except Exception as e:
        print(f"Error in register: {e}")
        return jsonify({"message": "Failed to register user"}), 500
    finally:
        db_connection.close()


def _login_impl():
    if request.is_json:
        data = request.get_json()
        username = data.get("username")
        password = data.get("password")
    else:
        username = request.form.get("username")
        password = request.form.get("password")

    if not username or not password:
        return jsonify({"message": "Username and password are required"}), 400

    username = str(username).strip()
    password = str(password)

    db_connection = db.get_db_connection()
    if db_connection is None:
        return jsonify({"message": "Database connection failed"}), 500

    try:
        with db_connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, username, alias, user_colour, password_hash FROM users WHERE username = %s",
                (username,),
            )
            db_user = cursor.fetchone()
            if not db_user:
                return jsonify({"message": "Invalid username or password"}), 401

            user_id, db_username, alias, user_colour, password_hash = db_user

            if not db.verify_password(password, password_hash):
                return jsonify({"message": "Invalid username or password"}), 401

            if not db.looks_like_bcrypt(password_hash):
                new_hash = db.hash_password(password)
                cursor.execute(
                    "UPDATE users SET password_hash = %s WHERE id = %s",
                    (new_hash, user_id),
                )
                db_connection.commit()

            set_current_user(
                user_id=user_id,
                username=db_username,
                alias=alias,
                user_colour=user_colour,
            )
            return (
                jsonify(
                    {
                        "message": "Login successful",
                        "user": {
                            "id": user_id,
                            "username": db_username,
                            "alias": alias,
                            "colour": user_colour,
                        },
                    }
                ),
                200,
            )
    except Exception as e:
        print(f"Error in login: {e}")
        return jsonify({"message": "Login failed"}), 500
    finally:
        db_connection.close()


@bp.route("/register", methods=["POST"])
@bp.route("/api/register", methods=["POST"])
def register():
    return _register_impl()


@bp.route("/login", methods=["POST"])
@bp.route("/api/login", methods=["POST"])
def login():
    return _login_impl()


@bp.route("/api/me", methods=["GET"])
@login_required
def me():
    return (
        jsonify(
            {
                "user": {
                    "id": session.get("user_id"),
                    "username": session.get("username"),
                    "alias": session.get("alias"),
                    "colour": session.get("user_colour"),
                }
            }
        ),
        200,
    )


@bp.route("/api/logout", methods=["POST"])
def logout():
    clear_current_user()
    return jsonify({"message": "Logged out"}), 200


# Re-export session helpers for other modules / tests
__all__ = [
    "bp",
    "create_personal_team",
    "get_current_user_id",
    "set_current_user",
    "clear_current_user",
    "login_required",
]
