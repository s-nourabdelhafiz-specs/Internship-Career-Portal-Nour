from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.internship import update_internship_status, get_all_internships
from models.user import get_all_users, delete_user_by_id

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
def dashboard():
    if session.get("role") != "Admin":
        flash("Please log in as an admin.", "error")
        return redirect(url_for("auth.login"))

    return render_template("admin_dashboard.html")


@admin_bp.route("/internships")
def admin_internships():
    if session.get("role") != "Admin":
        return redirect(url_for("auth.login"))
    internships = get_all_internships()
    return render_template("admin_internships.html", internships=internships)


@admin_bp.route("/internship/<int:posting_id>/moderate", methods=["POST"])
def moderate_internship(posting_id):
    if session.get("role") != "Admin":
        return redirect(url_for("auth.login"))
    status = request.form.get("status")
    update_internship_status(posting_id, status)
    return redirect(url_for("admin.admin_internships"))


@admin_bp.route("/users")
def admin_users():
    if session.get("role") != "Admin":
        return redirect(url_for("auth.login"))
    users = get_all_users()
    return render_template("admin_users.html", users=users)


@admin_bp.route("/user/<int:user_id>/delete", methods=["POST"])
def delete_user(user_id):
    if session.get("role") != "Admin":
        return redirect(url_for("auth.login"))
    delete_user_by_id(user_id)
    return redirect(url_for("admin.admin_users"))