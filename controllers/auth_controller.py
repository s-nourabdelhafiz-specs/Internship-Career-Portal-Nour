
from flask import Blueprint, request, session, redirect, url_for, flash, render_template
import bcrypt
import secrets
import hashlib
import re

from models.user import (
    create_user,
    get_user_by_email,
    create_password_reset_token,
    get_valid_reset_token,
    update_user_password,
    mark_reset_token_as_used
)

from models.student import create_student


auth_bp = Blueprint("auth", __name__)


def validate_registration(full_name, email, password, graduation_year):

    if (
        len(full_name) < 2
        or len(full_name) > 100
        or not all(c.isalpha() or c in " '-." for c in full_name)
    ):
        return "Please enter a valid name."

    email_pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

    if not re.fullmatch(email_pattern, email):
        return "Please enter a valid email address."

    if len(password) < 6:
        return "Password must be at least 6 characters."

    if graduation_year:
        if not graduation_year.isdigit() or not 1900 <= int(graduation_year) <= 2100:
            return "Please enter a valid graduation year."

    return None


@auth_bp.route("/register", methods=["GET", "POST"])
def register_student():

    if request.method == "GET":
        return render_template("register.html")

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    university = request.form.get("university", "").strip()
    major = request.form.get("major", "").strip()
    graduation_year = request.form.get("graduation_year", "").strip()
    skills = request.form.get("skills", "").strip()
    cv_link = request.form.get("cv_link", "").strip()

    if not full_name or not email or not password:
        flash("Please fill in all required fields.", "error")
        return redirect(url_for("auth.register_student"))

    validation_error = validate_registration(
        full_name,
        email,
        password,
        graduation_year
    )

    if validation_error:
        flash(validation_error, "error")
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
            graduation_year or None,
            skills,
            cv_link
        )

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("auth.login"))

    except Exception as e:
        print("REGISTRATION ERROR:", repr(e), flush=True)
        return "REGISTRATION ERROR: Registration failed.", 500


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
        print("LOGIN ERROR:", repr(e), flush=True)
        flash("Something went wrong. Please try again.", "error")
        return redirect(url_for("auth.login"))


@auth_bp.route("/logout")
def logout():

    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "GET":
        return render_template("forgot_password.html")

    email = request.form.get("email", "").strip().lower()

    try:
        user = get_user_by_email(email)

        if not user:
            flash("No account found with this email.", "error")
            return redirect(url_for("auth.forgot_password"))

        raw_token = secrets.token_urlsafe(32)

        token_hash = hashlib.sha256(
            raw_token.encode("utf-8")
        ).hexdigest()

        create_password_reset_token(
            user["user_id"],
            token_hash
        )

        reset_url = url_for(
            "auth.reset_password",
            token=raw_token,
            _external=True
        )

        print("PASSWORD RESET LINK:", reset_url, flush=True)

        flash(
            f"Development Reset Link: {reset_url}",
            "success"
        )

    except Exception as e:
        print("PASSWORD RESET REQUEST ERROR:", repr(e), flush=True)
        flash("Something went wrong. Please try again.", "error")

    return redirect(url_for("auth.forgot_password"))


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    reset_token = get_valid_reset_token(token_hash)

    if not reset_token:
        flash(
            "This reset link is invalid, expired, or already used.",
            "error"
        )
        return redirect(url_for("auth.forgot_password"))

    if request.method == "GET":
        return render_template("reset_password.html")

    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")

    if new_password != confirm_password:
        flash("Passwords do not match.", "error")
        return redirect(url_for("auth.reset_password", token=token))

    if len(new_password) < 6:
        flash(
            "Password must be at least 6 characters.",
            "error"
        )
        return redirect(url_for("auth.reset_password", token=token))

    password_hash = bcrypt.hashpw(
        new_password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    try:
        update_user_password(
            reset_token["user_id"],
            password_hash
        )

        mark_reset_token_as_used(token_hash)

        flash(
            "Your password has been reset successfully. Please log in.",
            "success"
        )

        return redirect(url_for("auth.login"))

    except Exception as e:
        print("PASSWORD RESET ERROR:", repr(e), flush=True)
        flash("Something went wrong. Please try again.", "error")
        return redirect(url_for("auth.reset_password", token=token))
