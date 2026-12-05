"""Team listing routes."""

from flask import Blueprint, jsonify

from .auth_session import get_current_user_id, login_required
from . import db

bp = Blueprint("teams", __name__)


@bp.route("/teams", methods=["GET"])
@bp.route("/api/teams", methods=["GET"])
@login_required
def get_teams():
    """Get all teams the user is a member of."""
    user_id = get_current_user_id()
    db_connection = db.get_db_connection()
    if db_connection is None:
        return jsonify({"message": "Database connection failed"}), 500

    try:
        with db_connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT t.id, t.team_name, t.team_description, t.is_personal, t.created_at,
                    tm.team_role
                FROM teams t
                INNER JOIN team_members tm ON t.id = tm.team_id
                WHERE tm.user_id = %s
                ORDER BY t.is_personal DESC, t.team_name
                """,
                (user_id,),
            )
            teams = cursor.fetchall()
            return (
                jsonify(
                    {
                        "teams": [
                            {
                                "id": team[0],
                                "name": team[1],
                                "description": team[2],
                                "is_personal": team[3],
                                "created_at": team[4].isoformat() if team[4] else None,
                                "role": team[5],
                            }
                            for team in teams
                        ]
                    }
                ),
                200,
            )
    except Exception as e:
        print(f"Error fetching teams: {e}")
        return jsonify({"message": "Failed to fetch teams"}), 500
    finally:
        db_connection.close()
