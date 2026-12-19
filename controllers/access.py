import hmac
import secrets
from functools import wraps

from flask import abort, current_app, flash, redirect, request, session, url_for


def role_required(role):
    """Only a logged-in user with this role may open the view."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please log in to continue.", "warning")
                for endpoint in ("auth.login", "login"):
                    if endpoint in current_app.view_functions:
                        return redirect(url_for(endpoint, next=request.path))
                abort(401)
            if session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def csrf_token():
    token = session.get("_csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf"] = token
    return token


def verify_csrf():
    """Call at the top of every POST handler."""
    sent = request.form.get("csrf_token", "").encode()
    expected = session.get("_csrf", "").encode()
    if not expected or not hmac.compare_digest(sent, expected):
        abort(400)
