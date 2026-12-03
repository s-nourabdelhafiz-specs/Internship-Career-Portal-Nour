from flask import Flask, render_template, request, session, redirect, url_for
from db import get_db_connection
from controllers.auth_controller import register_student, login_user
from controllers.student_controller import edit_student_profile, track_applications
from werkzeug.security import generate_password_hash
from models.user import get_user_by_email
from models.student import get_student_by_user_id

app = Flask(__name__)

app.secret_key = "internship_portal_secret_key"


@app.route("/")
def home():
    return render_template("register.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        user_id = register_student()
        return "Student registered successfully!"

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = login_user()

        if user:
            session["user_id"] = user["user_id"]

            student = get_student_by_user_id(session["user_id"])

            if student:
                return render_template(
                    "student_dashboard.html",
                    student=student
                )

            return "Student profile not found!"

        return "Invalid email or password!"

    return render_template("login.html")


@app.route("/edit-profile", methods=["GET", "POST"])
def edit_profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    if request.method == "POST":
        edit_student_profile(user_id)

        student = get_student_by_user_id(user_id)

        return render_template(
            "student_dashboard.html",
            student=student
        )

    student = get_student_by_user_id(user_id)

    return render_template(
        "edit_profile.html",
        student=student
    )


@app.route("/my-applications")
def my_applications():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    student = get_student_by_user_id(user_id)

    if not student:
        return "Student profile not found!"

    applications = track_applications(student["student_id"])

    return render_template(
        "my_applications.html",
        applications=applications
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if request.method == "POST":
        email = request.form["email"]
        new_password = request.form["password"]

        user = get_user_by_email(email)

        if user:
            password_hash = generate_password_hash(new_password)

            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                "UPDATE users SET password_hash = %s WHERE email = %s",
                (password_hash, email)
            )

            connection.commit()
            cursor.close()
            connection.close()

            return "Password updated successfully!"

        return "Email not found!"

    return """
    <form method="POST">
        <input type="email" name="email" placeholder="Email" required>
        <input type="password" name="password" placeholder="New Password" required>
        <button type="submit">Change Password</button>
    </form>
    """

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5002, debug=False)