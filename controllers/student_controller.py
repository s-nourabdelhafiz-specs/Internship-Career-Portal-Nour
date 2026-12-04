from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.application import Application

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