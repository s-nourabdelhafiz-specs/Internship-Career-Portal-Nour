from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.internship import Internship
from models.application import Application
from db import get_connection

employer_bp = Blueprint("employer", __name__, url_prefix="/employer")


def get_current_employer_id():
    if session.get("employer_id"):
        return session.get("employer_id")
    user_id = session.get("user_id")
    if not user_id:
        return None
    db = get_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT employer_id FROM employers WHERE user_id = %s", (user_id,))
    row = cursor.fetchone()
    cursor.close()
    db.close()
    if row:
        session["employer_id"] = row["employer_id"]
        return row["employer_id"]
    return None


@employer_bp.route("/dashboard")
def dashboard():
    if session.get("role") != "Employer":
        return redirect(url_for("auth.login"))
    employer_id = get_current_employer_id()
    internships = Internship.get_by_employer(employer_id) if employer_id else []
    return render_template("employer_dashboard.html", internships=internships)


@employer_bp.route("/post-internship", methods=["GET", "POST"])
def post_internship():
    if session.get("role") != "Employer":
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        employer_id = get_current_employer_id()
        title = request.form["title"]
        description = request.form["description"]
        requirements = request.form.get("requirements") or request.form.get("qualifications", "")
        location = request.form["location"]
        work_type = request.form.get("work_type") or request.form.get("workType", "")
        duration = request.form["duration"]
        stipend = request.form["stipend"]
        deadline = request.form["deadline"]
        industry = request.form["industry"]

        success, msg = Internship.create(
            employer_id,
            title,
            description,
            requirements,
            location,
            work_type,
            duration,
            stipend,
            deadline,
            industry,
        )
        flash(msg)
        if success:
            return redirect(url_for("employer.dashboard"))
    return render_template("post_internship.html")


@employer_bp.route("/applicants/<int:posting_id>")
def view_applicants(posting_id):
    if session.get("role") != "Employer":
        return redirect(url_for("auth.login"))
    employer_id = get_current_employer_id()
    if not employer_id or not Internship.verify_ownership(posting_id, employer_id):
        flash("Access denied.")
        return redirect(url_for("employer.dashboard"))

    applicants = Application.get_applicants_by_posting(posting_id)
    return render_template("view_applicants.html", applicants=applicants, posting_id=posting_id)


@employer_bp.route("/update-status/<int:application_id>/<int:posting_id>", methods=["POST"])
def update_status(application_id, posting_id):
    if session.get("role") != "Employer":
        return redirect(url_for("auth.login"))
    employer_id = get_current_employer_id()
    if not employer_id or not Internship.verify_ownership(posting_id, employer_id):
        flash("Access denied.")
        return redirect(url_for("employer.dashboard"))

    new_status = request.form["status"]
    if Application.update_status(application_id, new_status, employer_id):
        flash("Application status updated.")
    else:
        flash("Unauthorized or invalid application.")
    return redirect(url_for("employer.view_applicants", posting_id=posting_id))