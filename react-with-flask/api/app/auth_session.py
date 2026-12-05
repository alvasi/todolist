"""Session helpers and login_required decorator."""

from functools import wraps

from flask import jsonify, session


def get_current_user_id():
    return session.get("user_id")


def set_current_user(user_id, username, alias, user_colour):
    session["user_id"] = user_id
    session["username"] = username
    session["alias"] = alias
    session["user_colour"] = user_colour
    session.permanent = True


def clear_current_user():
    session.clear()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not get_current_user_id():
            return jsonify({"message": "Authentication required"}), 401
        return f(*args, **kwargs)

    return decorated_function
