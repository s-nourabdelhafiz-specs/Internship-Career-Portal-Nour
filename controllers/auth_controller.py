
from flask import Blueprint, request, session, redirect, url_for, flash, render_template
import bcrypt

from models.user import create_user, get_user_by_email
from models.student import create_student


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register_student():
    if request.method == "GET":
        return render_template("register.html")

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    university = request.form.get("university", "").strip()
    major = request.form.get("major", "").strip()
    graduation_year = request.form.get("graduation_year") or None
    skills = request.form.get("skills", "").strip()
    cv_link = request.form.get("cv_link", "").strip()

    if not full_name or not email or not password:
        flash("Please fill in all required fields.", "error")
        return redirect(url_for("auth.register_student"))

    try:
        existing_user = get_user_by_email(email)

        if existing_user:
            flash("This email is already registered.", "error")
            return redirect(url_for("auth.register_student"))

        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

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

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("auth.login"))

    except Exception as e:
        print("REGISTRATION ERROR:", repr(e))
        return f"REGISTRATION ERROR: {repr(e)}", 500


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    try:
        user = get_user_by_email(email)

        if not user:
            flash("Invalid email or password.", "error")
            return redirect(url_for("auth.login"))

        if user["account_status"] != "Active":
            flash("Your account is not active.", "error")
            return redirect(url_for("auth.login"))

        try:
            password_valid = bcrypt.checkpw(
                password.encode("utf-8"),
                user["password_hash"].encode("utf-8")
            )
        except ValueError:
            password_valid = False

        if not password_valid:
            flash("Invalid email or password.", "error")
            return redirect(url_for("auth.login"))

        session.clear()
        session["user_id"] = user["user_id"]
        session["role"] = user["role"]

        if user["role"] == "Student":
            return redirect(url_for("student.dashboard"))

        if user["role"] == "Employer":
            return redirect(url_for("employer.dashboard"))

        if user["role"] == "Admin":
            return redirect(url_for("admin.dashboard"))

        session.clear()
        flash("Unknown account role.", "error")
        return redirect(url_for("auth.login"))

    except Exception as e:
        print("LOGIN ERROR:", repr(e))
        flash("Something went wrong. Please try again.", "error")
        return redirect(url_for("auth.login"))


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
