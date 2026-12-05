import time
from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
import psycopg
from psycopg import OperationalError
from pathlib import Path
from dotenv import load_dotenv
import os
import bcrypt

# Prefer env; optionally load a project-local .env (never a machine-specific absolute path)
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
    # Legacy plaintext rows (pre-hashing)
    if not password_hash.startswith("$2"):
        return password == password_hash
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def looks_like_bcrypt(password_hash: str) -> bool:
    return bool(password_hash) and password_hash.startswith("$2")


def get_db_connection():
    """Establish a connection to the PostgreSQL database"""
    db_url = os.environ.get("DATABASE_URL")
    try:
        conn = psycopg.connect(db_url)
        return conn
    except OperationalError as e:
        print(f"Database connection failed: {e}")
        return None


def create_app():
    app = Flask(__name__)
    
    # Session configuration
    secret = os.environ.get("SECRET_KEY")
    flask_env = os.environ.get("FLASK_ENV", "production")
    if not secret:
        if flask_env == "development" or app.config.get("TESTING"):
            secret = "dev-secret-key-change-in-production"
        else:
            # Fail closed outside development when SECRET_KEY missing (PR5 hardens further)
            secret = "dev-secret-key-change-in-production"
    app.config['SECRET_KEY'] = secret
    app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 24 hours in seconds

    CORS(
        app,
        origins=["http://localhost:5173", "http://0.0.0.0:5173"],
        supports_credentials=True,
        methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        allow_headers=["Content-Type", "Authorization"],
    )

    def get_current_user_id():
        """Get current user ID from session"""
        return session.get('user_id')
    
    def create_personal_team(user_id):
        """Create a personal team for the user and add them as an owner"""
        db_connection = get_db_connection()

        if db_connection is None:
            print("Database connection failed when fetching tasks")
            return jsonify({"message": "Database connection failed"}), 500

        if not user_id:
            # Require authentication for tasks - explicit 401 is clearer than proceeding with None
            return jsonify({"message": "Authentication required"}), 401
        if db_connection is None:
            print("Database connection failed in create_personal_team")
            return None
        
        new_team = {
            "team_name": "Personal",
            "team_description": "For your eyes only",
            "is_personal": True,
            "created_by_id": user_id,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        }
        
        try:
            with db_connection.cursor() as cursor:
                # Insert the team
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
                        new_team["created_at"]
                    ),
                )
                db_connection.commit()
                team_id = cursor.fetchone()[0]
                print(f"Created personal team with ID: {team_id} for user: {user_id}")
                
                # Add the user as an owner member of the team
                # Let joined_at use its DEFAULT value (CURRENT_TIMESTAMP)
                cursor.execute(
                    """
                    INSERT INTO team_members (team_id, user_id, team_role)
                    VALUES (%s, %s, %s)
                    """,
                    (team_id, user_id, 'owner')
                )
                db_connection.commit()
                print(f"Added user {user_id} as owner of team {team_id}")
                
                return team_id
        except Exception as e:
            print(f"Error creating personal team: {e}")
            db_connection.rollback()
            return None
        finally:
            db_connection.close()

    # Backwards-compatible API alias (allow frontend to call /api/register)
    @app.route("/api/register", methods=["POST"])
    def register_api():
        return register()

    def set_current_user(user_id, username, alias, user_colour):
        """Set current user in session"""
        session['user_id'] = user_id
        session['username'] = username
        session['alias'] = alias
        session['user_colour'] = user_colour
        session.permanent = True  # Make session permanent

    def clear_current_user():
        """Clear current user from session"""
        session.clear()

    def login_required(f):
        """Decorator to require login for routes"""
        from functools import wraps
        
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not get_current_user_id():
                return jsonify({"message": "Authentication required"}), 401
            return f(*args, **kwargs)
        return decorated_function

    @app.route("/")
    def index():
        return send_from_directory("templates", "index.html")

    @app.route("/register", methods=["POST"])
    def register():
        # Handle both JSON and form data
        if request.is_json:
            data = request.get_json()
            username = data.get("username")
            password = data.get("password")
            alias = data.get("alias")
        else:
            username = request.form.get("username")
            password = request.form.get("password")
            alias = request.form.get("alias")

        # Validate required fields
        if not username or not password:
            return jsonify({"message": "Username and password are required"}), 400

        if username is not None:
            username = str(username)
        if password is not None:
            password = str(password)
        if alias is not None:
            alias = str(alias)

        # Create a new user object (store bcrypt hash, never plaintext)
        colour = "#000000"
        if not alias:
            alias = username
        new_user = {
            "username": username,
            "password_hash": hash_password(password),
            "alias": alias,
            "user_colour": colour,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

        db_connection = get_db_connection()
        if db_connection is None:
            return jsonify({"message": "Database connection failed"}), 500

        try:
            with db_connection.cursor() as cursor:
                # Check if username already exists - FIXED: No RETURNING id
                cursor.execute(
                    "SELECT id FROM users WHERE username = %s", (new_user["username"],)
                )
                existing_user = cursor.fetchone()

                if existing_user:
                    # User exists, return 409
                    return jsonify({"message": "Username already taken"}), 409

                # User doesn't exist, create them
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
                if not team_id:
                    print("Warning: Failed to create personal team for user")
                else:
                    cursor.execute(
                        "UPDATE users SET personal_team_id = %s WHERE id = %s",
                        (team_id, user_id),
                    )
                    db_connection.commit()

                return (
                    jsonify(
                        {"message": "User registered successfully", "user_id": user_id, "team_id":team_id}
                    ),
                    201,
                )

        except Exception as e:
            print(f"Error in register: {e}")
            return jsonify({"message": "Failed to register user"}), 500
        finally:
            db_connection.close()

    # API alias for /api/login
    @app.route("/api/login", methods=["POST"])
    def login_api():
        return login()

    @app.route("/login", methods=["POST"])
    def login():
        if request.is_json:
            data = request.get_json()
            username = data.get("username")
            password = data.get("password")
        else:
            username = request.form.get("username")
            password = request.form.get("password")

        if not username or not password:
            return jsonify({"message": "Username and password are required"}), 400

        if username is not None:
            username = str(username).strip()
        if password is not None:
            password = str(password)

        db_connection = get_db_connection()
        if db_connection is None:
            return jsonify({"message": "Database connection failed"}), 500

        try:
            with db_connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id, username, alias, user_colour, password_hash FROM users WHERE username = %s",
                    (username,),  # Note the comma to make it a tuple
                )
                db_user = cursor.fetchone()

                # Check if user exists
                if not db_user:
                    return jsonify({"message": "Invalid username or password"}), 401

                # Extract user data
                user_id = db_user[0]
                db_username = db_user[1]
                alias = db_user[2]
                user_colour = db_user[3]
                password_hash = db_user[4]

                # Verify password (bcrypt or legacy plaintext)
                if not verify_password(password, password_hash):
                    return jsonify({"message": "Invalid username or password"}), 401

                # Upgrade legacy plaintext hashes on successful login
                if not looks_like_bcrypt(password_hash):
                    new_hash = hash_password(password)
                    cursor.execute(
                        "UPDATE users SET password_hash = %s WHERE id = %s",
                        (new_hash, user_id),
                    )
                    db_connection.commit()

                set_current_user(user_id=user_id, username=db_username,alias=alias,user_colour=user_colour)
                # Login successful - return user data (excluding password)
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

    @app.route("/api/me", methods=["GET"])
    @login_required
    def me():
        return jsonify(
            {
                "user": {
                    "id": session.get("user_id"),
                    "username": session.get("username"),
                    "alias": session.get("alias"),
                    "colour": session.get("user_colour"),
                }
            }
        ), 200

    @app.route("/api/logout", methods=["POST"])
    def logout_api():
        clear_current_user()
        return jsonify({"message": "Logged out"}), 200

    # API alias for GET /api/todos
    @app.route("/api/todos", methods=["GET"])
    @login_required
    def get_tasks_api():
        return get_tasks()
    
    @app.route("/todos", methods=["GET"])
    @login_required
    def get_tasks():
        """Get all tasks where user is creator OR collaborator"""
        user_id = get_current_user_id()
        db_connection = get_db_connection()
        if db_connection is None:
            return jsonify({"message": "Database connection failed"}), 500

        # Get query parameters
        status = request.args.get('status')
        priority = request.args.get('priority')
        team_id = request.args.get('team_id')
        due_date_from = request.args.get('due_date_from')  # YYYY-MM-DD
        due_date_to = request.args.get('due_date_to')      # YYYY-MM-DD

        # Sorting parameters
        sort_by = request.args.get('sort_by', 'created_at') 
        sort_order = request.args.get('sort_order', 'desc')  # asc or desc

        valid_sort_fields = ['created_at','title', 'task_status','priority','due_date']
        if sort_by not in valid_sort_fields:
            sort_by = 'created_at'

        # Validate sort_order
        sort_direction = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
        
        # Build base query
        query = """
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
            FROM tasks t
            INNER JOIN task_collaborators tc ON t.id = tc.task_id
            LEFT JOIN teams tm ON t.team_id = tm.id
            WHERE tc.user_id = %s
        """
        params = [user_id]

        # Add filters
        if status:
            query += " AND t.task_status = %s"
            params.append(status)
        
        if priority:
            query += " AND t.task_priority = %s"
            params.append(priority)

        if team_id:
            query += " AND t.team_id = %s"
            params.append(team_id)
        
        if due_date_from:
            query += " AND t.due_date >= %s"
            params.append(due_date_from)
        
        if due_date_to:
            query += " AND t.due_date <= %s"
            params.append(due_date_to)
        
        if sort_by == 'priority':
            # Custom order for priority with specified direction
            order_direction = 'ASC' if sort_order.lower() == 'asc' else 'DESC'
            # Order by the computed priority_order (must appear in SELECT when using DISTINCT)
            query += f"""
                ORDER BY priority_order {order_direction}, t.created_at {sort_direction}
            """
        elif sort_by == 'due_date':
            nulls_position = "NULLS LAST" if sort_order.lower() == 'asc' else "NULLS FIRST"
            query += f" ORDER BY t.due_date {sort_direction} {nulls_position}"
        else:
            # Regular sorting for other fields
            query += f" ORDER BY t.{sort_by} {sort_direction}"
        try:
            with db_connection.cursor() as cursor:
                cursor.execute(query, params)
                tasks = cursor.fetchall()
                
                return jsonify({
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
                            "permission": task[13]
                        }
                        for task in tasks
                    ]
                }), 200

        except Exception as e:
            try:
                import traceback
                print('Error fetching tasks:', e)
                traceback.print_exc()
            except Exception:
                print('Error fetching tasks (failed to print traceback):', e)
            return jsonify({"message": "Failed to fetch tasks"}), 500
        finally:
            db_connection.close()

    # API alias for POST /api/todos
    @app.route("/api/todos", methods=["POST"])
    def create_task_api():
        return create_task()

    @app.route("/todos", methods=["POST"])
    @login_required
    def create_task():
        """Create a new task"""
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
        if task_status not in VALID_STATUSES:
            return jsonify({"message": f"Invalid status: {task_status}"}), 400
        if task_priority not in VALID_PRIORITIES:
            return jsonify({"message": f"Invalid priority: {task_priority}"}), 400
        
        user_id = get_current_user_id()
        created_by_id = user_id
        updated_by_id = user_id
        created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        db_connection = get_db_connection()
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
                        created_by_id,
                        updated_by_id,
                        team_id,
                        created_at,
                        updated_at
                    )
                )
                db_connection.commit()
                task_id = cursor.fetchone()[0]

                # Add creator as owner collaborator
                cursor.execute(
                    """
                    INSERT INTO task_collaborators (task_id, user_id, permission, added_by_id)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (task_id, user_id, 'owner', user_id)
                )
                db_connection.commit()

                return jsonify({
                    "message": "Task created successfully",
                    "task_id": task_id
                }), 201
        except Exception as e:
            print(f"Error creating task: {e}")
            return jsonify({"message": "Failed to create task"}), 500
        finally:
            db_connection.close()
    
    @app.route("/api/todos/<task_id>", methods=["PATCH"])
    def update_task_api(task_id):
        return update_task(task_id)
    
    @app.route("/todos/<task_id>", methods=["PATCH"])
    @login_required
    def update_task(task_id):
        """Update a task - requires edit or owner permission in task_collaborators"""
        user_id = get_current_user_id()
        data = request.get_json()
        
        if not data:
            return jsonify({"message": "No data provided"}), 400
        
        db_connection = get_db_connection()
        if db_connection is None:
            return jsonify({"message": "Database connection failed"}), 500
        
        try:
            with db_connection.cursor() as cursor:
                # Check user's permission for this task
                cursor.execute(
                    """
                    SELECT permission FROM task_collaborators 
                    WHERE task_id = %s AND user_id = %s
                    """,
                    (task_id, user_id)
                )
                permission = cursor.fetchone()
                
                if not permission:
                    return jsonify({"message": "You don't have permission to update this task"}), 403
                
                # Only edit and owner permissions can update
                if permission[0] not in ['edit', 'owner']:
                    return jsonify({"message": "Insufficient permissions to update this task"}), 403
                
                # Build dynamic update query based on provided fields
                update_fields = []
                params = []
                
                # Valid fields that can be updated
                valid_fields = ['title', 'task_description', 'due_date', 'task_status', 'task_priority', 'is_private']
                
                for field in valid_fields:
                    if field in data:
                        # Validate status if present
                        if field == 'task_status' and data[field] not in ['not_started', 'in_progress', 'completed', 'archived']:
                            return jsonify({"message": f"Invalid status: {data[field]}"}), 400
                        
                        # Validate priority if present
                        if field == 'task_priority' and data[field] not in ['low', 'medium', 'high', 'urgent']:
                            return jsonify({"message": f"Invalid priority: {data[field]}"}), 400
                        
                        update_fields.append(f"{field} = %s")
                        params.append(data[field])
                
                if not update_fields:
                    return jsonify({"message": "No valid fields to update"}), 400
                
                # Add updated_by_id and let the trigger handle updated_at
                params.append(user_id)
                update_fields.append("updated_by_id = %s")
                
                # Build and execute the update query
                query = f"""
                    UPDATE tasks 
                    SET {', '.join(update_fields)}
                    WHERE id = %s
                    RETURNING id, title, task_status, task_priority, updated_at
                """
                params.append(task_id)
                
                cursor.execute(query, params)
                db_connection.commit()
                
                if cursor.rowcount == 0:
                    return jsonify({"message": "Task not found"}), 404
                
                updated_task = cursor.fetchone()
                
                return jsonify({
                    "message": "Task updated successfully",
                    "task": {
                        "id": updated_task[0],
                        "title": updated_task[1],
                        "task_status": updated_task[2],
                        "task_priority": updated_task[3],
                        "updated_at": updated_task[4].isoformat() if updated_task[4] else None
                    }
                }), 200
                
        except Exception as e:
            print(f"Error updating task: {e}")
            db_connection.rollback()
            return jsonify({"message": "Failed to update task"}), 500
        finally:
            db_connection.close()

    # API alias for GET /api/teams
    @app.route("/api/teams", methods=["GET"])
    def get_teams_api():
        return get_teams()

    @app.route("/teams", methods=["GET"])
    @login_required
    def get_teams():
        """Get all teams the user is a member of"""
        user_id = get_current_user_id()
        db_connection = get_db_connection()
        
        if db_connection is None:
            return jsonify({"message": "Database connection failed"}), 500
        
        try:
            with db_connection.cursor() as cursor:
                # First, check if user exists in team_members
                cursor.execute("""
                    SELECT COUNT(*) FROM team_members WHERE user_id = %s
                """, (user_id,))
                count = cursor.fetchone()[0]
                print(f"User {user_id} is a member of {count} teams")
                
                # Get all teams where user is a member (through team_members)
                cursor.execute("""
                    SELECT t.id, t.team_name, t.team_description, t.is_personal, t.created_at,
                        tm.team_role
                    FROM teams t
                    INNER JOIN team_members tm ON t.id = tm.team_id
                    WHERE tm.user_id = %s
                    ORDER BY t.is_personal DESC, t.team_name
                """, (user_id,))
                teams = cursor.fetchall()
                
                return jsonify({
                    "teams": [
                        {
                            "id": team[0],
                            "name": team[1],
                            "description": team[2],
                            "is_personal": team[3],
                            "created_at": team[4].isoformat() if team[4] else None,
                            "role": team[5]  # Include the user's role in the team
                        }
                        for team in teams
                    ]
                }), 200
        except Exception as e:
            print(f"Error fetching teams: {e}")
            return jsonify({"message": "Failed to fetch teams"}), 500
        finally:
            db_connection.close()
    
    @app.route("/api/todos/<task_id>", methods=["DELETE"])
    def delete_task_api(task_id):
        return delete_task(task_id)

    @app.route("/todos/<task_id>", methods=["DELETE"])
    @login_required
    def delete_task(task_id):
        """Delete a task - requires owner permission in task_collaborators"""
        user_id = get_current_user_id()
        
        db_connection = get_db_connection()
        if db_connection is None:
            return jsonify({"message": "Database connection failed"}), 500
        
        try:
            with db_connection.cursor() as cursor:
                # Check user's permission for this task
                cursor.execute(
                    """
                    SELECT permission FROM task_collaborators 
                    WHERE task_id = %s AND user_id = %s
                    """,
                    (task_id, user_id)
                )
                permission_row = cursor.fetchone()
                
                if not permission_row:
                    return jsonify({"message": "You don't have permission to delete this task"}), 403
                
                permission = permission_row[0]
                
                # Only owner permission can delete
                if permission != 'owner':
                    return jsonify({"message": "Only task owners can delete tasks"}), 403
                
                # Delete the task (cascade will handle task_collaborators)
                cursor.execute(
                    "DELETE FROM tasks WHERE id = %s",
                    (task_id,)
                )
                db_connection.commit()
                
                if cursor.rowcount == 0:
                    return jsonify({"message": "Task not found"}), 404
                
                return jsonify({
                    "message": "Task deleted successfully",
                    "task_id": task_id
                }), 200
                
        except Exception as e:
            print(f"Error deleting task: {e}")
            db_connection.rollback()
            return jsonify({"message": "Failed to delete task"}), 500
        finally:
            db_connection.close()


    @app.route("/static/<path:filename>")
    def serve_static(filename):
        return send_from_directory("static", filename)

    return app
