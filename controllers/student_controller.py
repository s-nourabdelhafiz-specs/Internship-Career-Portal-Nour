
from flask import request
from models.student import update_student
from models.application import get_student_applications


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
