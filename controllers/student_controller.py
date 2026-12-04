from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.application import Application, get_student_applications
from models.student import update_student

student_bp = Blueprint("student", __name__, url_prefix="/student")

@student_bp.route("/apply/<int:posting_id>", methods=["GET", "POST"])
def apply_internship(posting_id):
    if session.get("role") != "Student":
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        student_id = session.get("student_id")
        cover_letter = request.form["coverLetter"]
        success, msg = Application.submit(student_id, posting_id, cover_letter)
        flash(msg)
        if success:
            return redirect(url_for("student.dashboard"))
    return render_template("apply_internship.html", posting_id=posting_id)

def edit_student_profile(user_id):
    full_name = request.form["full_name"]
    university = request.form.get("university")
    major = request.form.get("major")
    graduation_year = request.form.get("graduation_year") or None
    skills = request.form.get("skills")
    cv_link = request.form.get("cv_link")

    update_student(
        user_id,
        full_name,
        university,
        major,
        graduation_year,
        skills,
        cv_link
    )

def track_applications(student_id):
    applications = get_student_applications(student_id)
    return applications