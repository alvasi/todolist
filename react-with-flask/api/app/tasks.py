"""Todo/task CRUD routes."""

import time
import traceback

from flask import Blueprint, jsonify, request

from .auth_session import get_current_user_id, login_required
from . import db

bp = Blueprint("tasks", __name__)


def _get_tasks_impl():
    user_id = get_current_user_id()
    db_connection = db.get_db_connection()
    if db_connection is None:
        return jsonify({"message": "Database connection failed"}), 500

    status = request.args.get("status")
    priority = request.args.get("priority")
    team_id = request.args.get("team_id")
    due_date_from = request.args.get("due_date_from")
    due_date_to = request.args.get("due_date_to")
    sort_by = request.args.get("sort_by", "created_at")
    sort_order = request.args.get("sort_order", "desc")

    try:
        limit = int(request.args.get("limit", 20))
    except (TypeError, ValueError):
        limit = 20
    try:
        offset = int(request.args.get("offset", 0))
    except (TypeError, ValueError):
        offset = 0
    limit = max(1, min(limit, 100))
    offset = max(0, offset)

    valid_sort_fields = ["created_at", "title", "task_status", "priority", "due_date"]
    if sort_by not in valid_sort_fields:
        sort_by = "created_at"

    sort_direction = "DESC" if sort_order.lower() == "desc" else "ASC"

    base_from = """
        FROM tasks t
        INNER JOIN task_collaborators tc ON t.id = tc.task_id
        LEFT JOIN teams tm ON t.team_id = tm.id
        WHERE tc.user_id = %s
    """
    params = [user_id]

    filters_sql = ""
    if status:
        filters_sql += " AND t.task_status = %s"
        params.append(status)
    if priority:
        filters_sql += " AND t.task_priority = %s"
        params.append(priority)
    if team_id:
        filters_sql += " AND t.team_id = %s"
        params.append(team_id)
    if due_date_from:
        filters_sql += " AND t.due_date >= %s"
        params.append(due_date_from)
    if due_date_to:
        filters_sql += " AND t.due_date <= %s"
        params.append(due_date_to)

    select_cols = """
        SELECT DISTINCT t.id, t.title, t.task_description, t.due_date,
            t.task_status, t.task_priority, t.is_private, t.created_by_id,
            t.updated_by_id, t.team_id, tm.team_name,t.created_at, t.updated_at, tc.permission,
            CASE t.task_priority
                WHEN 'low' THEN 1
                WHEN 'medium' THEN 2
                WHEN 'high' THEN 3
                WHEN 'urgent' THEN 4
                ELSE 5
            END AS priority_order
    """

    if sort_by == "priority":
        order_direction = "ASC" if sort_order.lower() == "asc" else "DESC"
        order_sql = f" ORDER BY priority_order {order_direction}, t.created_at {sort_direction}"
    elif sort_by == "due_date":
        nulls_position = "NULLS LAST" if sort_order.lower() == "asc" else "NULLS FIRST"
        order_sql = f" ORDER BY t.due_date {sort_direction} {nulls_position}"
    else:
        order_sql = f" ORDER BY t.{sort_by} {sort_direction}"

    count_query = (
        "SELECT COUNT(*) FROM (SELECT DISTINCT t.id "
        + base_from
        + filters_sql
        + ") AS counted"
    )
    query = select_cols + base_from + filters_sql + order_sql + " LIMIT %s OFFSET %s"
    page_params = list(params) + [limit, offset]

    try:
        with db_connection.cursor() as cursor:
            cursor.execute(count_query, params)
            total_row = cursor.fetchone()
            total = int(total_row[0]) if total_row else 0

            cursor.execute(query, page_params)
            tasks = cursor.fetchall()
            next_offset = offset + limit if (offset + limit) < total else None
            return (
                jsonify(
                    {
                        "tasks": [
                            {
                                "id": task[0],
                                "title": task[1],
                                "description": task[2],
                                "due_date": task[3].isoformat() if task[3] else None,
                                "task_status": task[4],
                                "task_priority": task[5],
                                "is_private": task[6],
                                "created_by_id": task[7],
                                "updated_by_id": task[8],
                                "team_id": task[9],
                                "team_name": task[10],
                                "created_at": task[11].isoformat() if task[11] else None,
                                "updated_at": task[12].isoformat() if task[12] else None,
                                "permission": task[13],
                            }
                            for task in tasks
                        ],
                        "total": total,
                        "next_offset": next_offset,
                        "limit": limit,
                        "offset": offset,
                    }
                ),
                200,
            )
    except Exception as e:
        try:
            print("Error fetching tasks:", e)
            traceback.print_exc()
        except Exception:
            print("Error fetching tasks (failed to print traceback):", e)
        return jsonify({"message": "Failed to fetch tasks"}), 500
    finally:
        db_connection.close()


def _create_task_impl():
    data = request.get_json() or {}
    title = data.get("title")
    task_description = data.get("task_description")
    due_date = data.get("due_date")
    task_status = data.get("task_status") or "not_started"
    task_priority = data.get("task_priority") or "medium"
    is_private = data.get("is_private", False)
    team_id = data.get("team_id")

    if not title or not str(title).strip():
        return jsonify({"message": "Title is required"}), 400
    if task_status not in db.VALID_STATUSES:
        return jsonify({"message": f"Invalid status: {task_status}"}), 400
    if task_priority not in db.VALID_PRIORITIES:
        return jsonify({"message": f"Invalid priority: {task_priority}"}), 400

    user_id = get_current_user_id()
    created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    updated_at = created_at
    db_connection = db.get_db_connection()
    if db_connection is None:
        return jsonify({"message": "Database connection failed"}), 500

    try:
        with db_connection.cursor() as cursor:
            if not team_id:
                cursor.execute(
                    "SELECT personal_team_id FROM users WHERE id = %s",
                    (user_id,),
                )
                row = cursor.fetchone()
                if not row or not row[0]:
                    return jsonify({"message": "No personal team found for user"}), 400
                team_id = row[0]

            cursor.execute(
                """
                SELECT 1 FROM team_members
                WHERE team_id = %s AND user_id = %s
                """,
                (team_id, user_id),
            )
            if cursor.fetchone() is None:
                return jsonify({"message": "You are not a member of this team"}), 403

            cursor.execute(
                """
                INSERT INTO tasks (title, task_description, due_date, task_status, task_priority,
                                is_private, created_by_id, updated_by_id, team_id, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    title,
                    task_description,
                    due_date,
                    task_status,
                    task_priority,
                    is_private,
                    user_id,
                    user_id,
                    team_id,
                    created_at,
                    updated_at,
                ),
            )
            db_connection.commit()
            task_id = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO task_collaborators (task_id, user_id, permission, added_by_id)
                VALUES (%s, %s, %s, %s)
                """,
                (task_id, user_id, "owner", user_id),
            )
            db_connection.commit()

            return (
                jsonify({"message": "Task created successfully", "task_id": task_id}),
                201,
            )
    except Exception as e:
        print(f"Error creating task: {e}")
        return jsonify({"message": "Failed to create task"}), 500
    finally:
        db_connection.close()


def _update_task_impl(task_id):
    user_id = get_current_user_id()
    data = request.get_json()
    if not data:
        return jsonify({"message": "No data provided"}), 400

    db_connection = db.get_db_connection()
    if db_connection is None:
        return jsonify({"message": "Database connection failed"}), 500

    try:
        with db_connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT permission FROM task_collaborators
                WHERE task_id = %s AND user_id = %s
                """,
                (task_id, user_id),
            )
            permission = cursor.fetchone()
            if not permission:
                return jsonify({"message": "You don't have permission to update this task"}), 403
            if permission[0] not in ["edit", "owner"]:
                return jsonify({"message": "Insufficient permissions to update this task"}), 403

            update_fields = []
            params = []
            valid_fields = [
                "title",
                "task_description",
                "due_date",
                "task_status",
                "task_priority",
                "is_private",
            ]
            for field in valid_fields:
                if field in data:
                    if field == "task_status" and data[field] not in db.VALID_STATUSES:
                        return jsonify({"message": f"Invalid status: {data[field]}"}), 400
                    if field == "task_priority" and data[field] not in db.VALID_PRIORITIES:
                        return jsonify({"message": f"Invalid priority: {data[field]}"}), 400
                    update_fields.append(f"{field} = %s")
                    params.append(data[field])

            if not update_fields:
                return jsonify({"message": "No valid fields to update"}), 400

            params.append(user_id)
            update_fields.append("updated_by_id = %s")
            params.append(task_id)

            query = f"""
                UPDATE tasks
                SET {', '.join(update_fields)}
                WHERE id = %s
                RETURNING id, title, task_status, task_priority, updated_at
            """
            cursor.execute(query, params)
            db_connection.commit()

            if cursor.rowcount == 0:
                return jsonify({"message": "Task not found"}), 404

            updated_task = cursor.fetchone()
            return (
                jsonify(
                    {
                        "message": "Task updated successfully",
                        "task": {
                            "id": updated_task[0],
                            "title": updated_task[1],
                            "task_status": updated_task[2],
                            "task_priority": updated_task[3],
                            "updated_at": updated_task[4].isoformat()
                            if updated_task[4]
                            else None,
                        },
                    }
                ),
                200,
            )
    except Exception as e:
        print(f"Error updating task: {e}")
        db_connection.rollback()
        return jsonify({"message": "Failed to update task"}), 500
    finally:
        db_connection.close()


def _delete_task_impl(task_id):
    user_id = get_current_user_id()
    db_connection = db.get_db_connection()
    if db_connection is None:
        return jsonify({"message": "Database connection failed"}), 500

    try:
        with db_connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT permission FROM task_collaborators
                WHERE task_id = %s AND user_id = %s
                """,
                (task_id, user_id),
            )
            permission_row = cursor.fetchone()
            if not permission_row:
                return jsonify({"message": "You don't have permission to delete this task"}), 403
            if permission_row[0] != "owner":
                return jsonify({"message": "Only task owners can delete tasks"}), 403

            cursor.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
            db_connection.commit()
            if cursor.rowcount == 0:
                return jsonify({"message": "Task not found"}), 404

            return (
                jsonify({"message": "Task deleted successfully", "task_id": task_id}),
                200,
            )
    except Exception as e:
        print(f"Error deleting task: {e}")
        db_connection.rollback()
        return jsonify({"message": "Failed to delete task"}), 500
    finally:
        db_connection.close()


@bp.route("/todos", methods=["GET"])
@bp.route("/api/todos", methods=["GET"])
@login_required
def get_tasks():
    return _get_tasks_impl()


@bp.route("/todos", methods=["POST"])
@bp.route("/api/todos", methods=["POST"])
@login_required
def create_task():
    return _create_task_impl()


@bp.route("/todos/<task_id>", methods=["PATCH"])
@bp.route("/api/todos/<task_id>", methods=["PATCH"])
@login_required
def update_task(task_id):
    return _update_task_impl(task_id)


@bp.route("/todos/<task_id>", methods=["DELETE"])
@bp.route("/api/todos/<task_id>", methods=["DELETE"])
@login_required
def delete_task(task_id):
    return _delete_task_impl(task_id)
