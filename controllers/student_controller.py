
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)

from models.application import Application, get_student_applications
from models.internship import Internship, save_internship, get_saved_internships
from models.notification import Notification
from models.student import get_student_by_user_id, update_student


student_bp = Blueprint("student", __name__, url_prefix="/student")


def get_current_student():
    if session.get("role") != "Student":
        return None

    user_id = session.get("user_id")

    if not user_id:
        return None

    student = get_student_by_user_id(user_id)

    if student:
        session["student_id"] = student["student_id"]

    return student


@student_bp.route("/dashboard")
def dashboard():
    student = get_current_student()

    if not student:
        flash("Please log in as a student.", "error")
        return redirect(url_for("auth.login"))

    return render_template("student_dashboard.html", student=student)


@student_bp.route("/edit-profile", methods=["GET", "POST"])
def edit_profile():
    student = get_current_student()

    if not student:
        flash("Please log in as a student.", "error")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        university = request.form.get("university", "").strip()
        major = request.form.get("major", "").strip()
        graduation_year = request.form.get("graduation_year") or None
        skills = request.form.get("skills", "").strip()
        cv_link = request.form.get("cv_link", "").strip()

        if not full_name:
            flash("Full name is required.", "error")
            return render_template("edit_profile.html", student=student)

        update_student(
            session["user_id"],
            full_name,
            university,
            major,
            graduation_year,
            skills,
            cv_link
        )

        flash("Profile updated successfully.", "success")
        return redirect(url_for("student.dashboard"))

    return render_template("edit_profile.html", student=student)


@student_bp.route("/my-applications")
@student_bp.route("/my-applications", endpoint="track_applications")
def my_applications():
    student = get_current_student()

    if not student:
        flash("Please log in as a student.", "error")
        return redirect(url_for("auth.login"))

    applications = get_student_applications(student["student_id"])

    return render_template(
        "my_applications.html",
        applications=applications
    )


@student_bp.route("/withdraw/<int:application_id>", methods=["POST"])
def withdraw_application(application_id):
    student = get_current_student()

    if not student:
        flash("Please log in as a student.", "error")
        return redirect(url_for("auth.login"))

    success, message = Application.withdraw(
        application_id,
        student["student_id"]
    )

    flash(message, "success" if success else "error")

    return redirect(url_for("student.my_applications"))


@student_bp.route("/apply/<int:posting_id>", methods=["GET", "POST"])
def apply(posting_id):
    student = get_current_student()

    if not student or not student.get("student_id"):
        flash("Please log in as a student to apply.", "error")
        return redirect(url_for("auth.login"))

    student_id = student["student_id"]
    internship = Internship.get_by_id(posting_id)

    if not internship:
        flash("Internship not found.", "error")
        return redirect(url_for("student.dashboard"))

    if request.method == "POST":
        cover_letter = request.form.get("cover_letter", "").strip()

        success, message = Application.submit(
            student_id,
            posting_id,
            cover_letter
        )

        flash(message, "success" if success else "error")

        if success:
            return redirect(url_for("student.my_applications"))

        return redirect(
            url_for("student.apply", posting_id=posting_id)
        )

    eligible, message = Application.check_eligibility(
        student_id,
        posting_id
    )

    if not eligible:
        flash(message, "error")
        return redirect(url_for("student.dashboard"))

    return render_template("apply_internship.html", internship=internship)


@student_bp.route("/save/<int:posting_id>", methods=["POST"])
def save_posting(posting_id):
    student = get_current_student()
    if not student:
        flash("Please log in as a student.", "error")
        return redirect(url_for("auth.login"))

    ok, message = save_internship(student["student_id"], posting_id)
    flash(message, "success" if ok else "error")
    return redirect(url_for("student.saved_internships"))


@student_bp.route("/saved")
def saved_internships():
    student = get_current_student()
    if not student:
        flash("Please log in as a student.", "error")
        return redirect(url_for("auth.login"))

    items = get_saved_internships(student["student_id"])
    return render_template("saved_internships.html", internships=items)


@student_bp.route("/notifications")
def notifications():
    if not get_current_student():
        flash("Please log in as a student.", "error")
        return redirect(url_for("auth.login"))

    items = Notification.get_by_user(session["user_id"])
    return render_template("notifications.html", notifications=items)


@student_bp.route("/notifications/<int:notification_id>/read", methods=["POST"])
def read_notification(notification_id):
    if not get_current_student():
        flash("Please log in as a student.", "error")
        return redirect(url_for("auth.login"))

    Notification.mark_as_read(notification_id, session["user_id"])
    return redirect(url_for("student.notifications"))
