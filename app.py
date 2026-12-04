import os

from flask import Flask, redirect, url_for
from controllers.internship_controller import internship_bp
from config import Config
from controllers.internship_controller import internship_bp
# from controllers.auth_controller import auth_bp          # Nour
# from controllers.student_controller import student_bp    # Nour / Hagar
# from controllers.employer_controller import employer_bp  # Hagar

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, "views", "templates")
STATIC_DIR = os.path.join(BASE_DIR, "views", "static")


def create_app():
    # Fail early with a clear message if the folders are not where Flask expects.
    for path in (TEMPLATE_DIR, STATIC_DIR):
        if not os.path.isdir(path):
            raise RuntimeError(f"Missing folder: {path}  (expected views/templates and views/static)")
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
    app.config.from_object(Config)
    app.register_blueprint(internship_bp)
    app.register_blueprint(internship_bp)
    # app.register_blueprint(auth_bp)
    # app.register_blueprint(student_bp)
    # app.register_blueprint(employer_bp)

    @app.route("/")
    def home():
        return redirect(url_for("internship.browse"))

    return app


app = create_app()
if __name__ == "__main__":
       app.run(debug=os.getenv("FLASK_DEBUG") == "1")
if __name__ == "__main__":
    app.run(debug=True)
