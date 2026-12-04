from flask import Flask, redirect, url_for
from config import Config
from controllers.internship_controller import internship_bp
from controllers.student_controller import student_bp
from controllers.employer_controller import employer_bp

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static",
)

app.config.from_object(Config)

app.register_blueprint(internship_bp)
app.register_blueprint(student_bp)
app.register_blueprint(employer_bp)

try:
    from controllers.auth_controller import auth_bp
    app.register_blueprint(auth_bp)
except ImportError:
    pass


@app.route("/")
def home():
    return redirect(url_for("internship.browse"))


if __name__ == "__main__":
    app.run()