

from flask import Blueprint, render_template, redirect, url_for, session, flash

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
def dashboard():
    if session.get("role") != "Admin":
        flash("Please log in as an admin.", "error")
        return redirect(url_for("auth.login"))

    return render_template("admin_dashboard.html")
