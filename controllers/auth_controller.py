from flask import request
from werkzeug.security import generate_password_hash, check_password_hash
from models.user import create_user, get_user_by_email
from models.student import create_student

def register_student():
    full_name = request.form["full_name"]
    email = request.form["email"]
    password = request.form["password"]
    university = request.form.get("university")
    major = request.form.get("major")
    graduation_year = request.form.get("graduation_year") or None
    skills = request.form.get("skills")
    cv_link = request.form.get("cv_link")

    password_hash = generate_password_hash(password)

    user_id = create_user(email, password_hash, "Student")

    create_student(
        user_id,
        full_name,
        university,
        major,
        graduation_year,
        skills,
        cv_link
    )

    return user_id

def login_user():
    email = request.form["email"]
    password = request.form["password"]

    user = get_user_by_email(email)

    if user and check_password_hash(user["password_hash"], password):
        return user

    return None