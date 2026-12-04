from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.application import Application, get_student_applications
from models.student import update_student
from db import get_connection

student_bp = Blueprint("student", __name__, url_prefix="/student")


def get_current_student_id():
    if session.get("student_id"):
        return session.get("student_id")
    user_id = session.get("user_id")
    if not user_id:
        return None
    db = get_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT student_id FROM students WHERE user_id = %s", (user_id,))
    row = cursor.fetchone()
    cursor.close()
    db.close()
    if row:
        session["student_id"] = row["student_id"]
        return row["student_id"]
    return None


@student_bp.route("/apply/<int:posting_id>", methods=["GET", "POST"])
def apply_internship(posting_id):
    if session.get("role") != "Student":
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        student_id = get_current_student_id()
        cover_letter = request.form.get("cover_letter") or request.form.get("coverLetter", "")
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
        cv_link,
    )


def track_applications(student_id):
    applications = get_student_applications(student_id)
    return applications