from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.internship import Internship
from models.application import Application
from models.notification import Notification
from db import get_db_connection

employer_bp = Blueprint("employer", __name__, url_prefix="/employer")

ALLOWED_STATUSES = {"Shortlisted", "Accepted", "Rejected"}


def get_current_employer_id():
    if session.get("role") != "Employer":
        return None
    if session.get("employer_id"):
        return session["employer_id"]
    user_id = session.get("user_id")
    if not user_id:
        return None
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT employer_id FROM employers WHERE user_id = %s", (user_id,))
        row = cursor.fetchone()
        if row:
            session["employer_id"] = row["employer_id"]
            return row["employer_id"]
        return None
    finally:
        cursor.close()
        conn.close()


@employer_bp.route("/dashboard")
def dashboard():
    employer_id = get_current_employer_id()
    if not employer_id:
        flash("Please log in as an employer.", "error")
        return redirect("/login")
    internships = Internship.get_by_employer(employer_id)
    return render_template("employer_dashboard.html", internships=internships)


@employer_bp.route("/post", methods=["GET", "POST"])
def post_internship():
    employer_id = get_current_employer_id()
    if not employer_id:
        flash("Please log in as an employer.", "error")
        return redirect("/login")

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        requirements = request.form.get("requirements", "").strip()
        location = request.form.get("location", "").strip()
        work_type = request.form.get("work_type", "").strip()
        industry = request.form.get("industry", "").strip()
        duration = request.form.get("duration", "").strip()
        stipend = request.form.get("stipend", "").strip()
        deadline = request.form.get("deadline", "").strip()

        if not all([title, description, requirements, location, work_type, industry, duration, deadline]):
            flash("Please fill in all required fields.", "error")
            return render_template("post_internship.html")

        success, message = Internship.create(
            employer_id=employer_id,
            title=title,
            description=description,
            requirements=requirements,
            location=location,
            work_type=work_type,
            duration=duration,
            stipend=stipend,
            deadline=deadline,
            industry=industry,
        )
        flash(message, "success" if success else "error")
        if success:
            return redirect(url_for("employer.dashboard"))
        return render_template("post_internship.html")

    return render_template("post_internship.html")


@employer_bp.route("/applicants/<int:posting_id>")
def view_applicants(posting_id):
    employer_id = get_current_employer_id()
    if not employer_id:
        flash("Please log in as an employer.", "error")
        return redirect("/login")

    if not Internship.verify_ownership(posting_id, employer_id):
        flash("Unauthorized access to this internship.", "error")
        return redirect(url_for("employer.dashboard"))

    applicants = Application.get_applicants_by_posting(posting_id)
    return render_template("view_applicants.html", applicants=applicants, posting_id=posting_id)


@employer_bp.route("/applicants/<int:posting_id>/update/<int:application_id>", methods=["POST"])
def update_status(posting_id, application_id):
    employer_id = get_current_employer_id()
    if not employer_id:
        flash("Please log in as an employer.", "error")
        return redirect("/login")

    if not Internship.verify_ownership(posting_id, employer_id):
        flash("Unauthorized action.", "error")
        return redirect(url_for("employer.dashboard"))

    new_status = request.form.get("status", "").strip()
    if new_status not in ALLOWED_STATUSES:
        flash("Invalid status value.", "error")
        return redirect(url_for("employer.view_applicants", posting_id=posting_id))

    updated = Application.update_status(application_id, new_status, posting_id, employer_id)
    if updated:
        Notification.create_for_application(application_id, new_status)
        flash(f"Application status updated to {new_status}.", "success")
    else:
        flash("Application does not belong to this internship or could not be updated.", "error")

    return redirect(url_for("employer.view_applicants", posting_id=posting_id))
from flask import request, redirect, url_for, session
from models.interview import create_interview

@employer_bp.route('/employer/application/<int:app_id>/interview', methods=['POST'])
def schedule_interview(app_id):
    if session.get('role') != 'Employer':
        return redirect(url_for('auth.login'))
    interview_date = request.form.get('interview_date')
    location = request.form.get('location')
    create_interview(app_id, interview_date, location)
    return redirect(request.referrer or url_for('employer.dashboard'))