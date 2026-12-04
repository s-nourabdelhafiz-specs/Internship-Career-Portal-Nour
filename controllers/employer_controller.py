from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.internship import Internship
from models.application import Application

employer_bp = Blueprint("employer", __name__, url_prefix="/employer")

@employer_bp.route("/dashboard")
def dashboard():
    if session.get("role") != "Employer":
        return redirect(url_for("auth.login"))
    employer_id = session.get("employer_id")
    internships = Internship.get_by_employer(employer_id)
    return render_template("employer_dashboard.html", internships=internships)

@employer_bp.route("/post-internship", methods=["GET", "POST"])
def post_internship():
    if session.get("role") != "Employer":
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        employer_id = session.get("employer_id")
        title = request.form["title"]
        description = request.form["description"]
        qualifications = request.form["qualifications"]
        location = request.form["location"]
        work_type = request.form["workType"]
        duration = request.form["duration"]
        stipend = request.form["stipend"]
        deadline = request.form["deadline"]
        industry = request.form["industry"]

        success, msg = Internship.create(employer_id, title, description, qualifications, location, work_type, duration, stipend, deadline, industry)
        flash(msg)
        if success:
            return redirect(url_for("employer.dashboard"))
    return render_template("post_internship.html")

@employer_bp.route("/applicants/<int:posting_id>")
def view_applicants(posting_id):
    if session.get("role") != "Employer":
        return redirect(url_for("auth.login"))
    employer_id = session.get("employer_id")
    if not Internship.verify_ownership(posting_id, employer_id):
        flash("Access denied.")
        return redirect(url_for("employer.dashboard"))

    applicants = Application.get_applicants_by_posting(posting_id)
    return render_template("view_applicants.html", applicants=applicants, posting_id=posting_id)

@employer_bp.route("/update-status/<int:application_id>/<int:posting_id>", methods=["POST"])
def update_status(application_id, posting_id):
    if session.get("role") != "Employer":
        return redirect(url_for("auth.login"))
    new_status = request.form["status"]
    Application.update_status(application_id, new_status)
    flash("Application status updated.")
    return redirect(url_for("employer.view_applicants", posting_id=posting_id))