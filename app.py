
import os

from flask import Flask, redirect, url_for

from config import Config
from controllers.auth_controller import auth_bp
from controllers.internship_controller import internship_bp
from controllers.student_controller import student_bp
from controllers.employer_controller import employer_bp
from controllers.admin_controller import admin_bp


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def create_app(config_name="default"):
    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static")
    )

    app.config.from_object(Config)

    if config_name == "testing":
        app.config["TESTING"] = True
    elif config_name == "development":
        app.config["DEBUG"] = True

    @app.context_processor
    def inject_global_nav():
        nav = {}
        nav["browse"] = url_for("internship.browse")
        return {"nav": nav}

    app.register_blueprint(auth_bp)
    app.register_blueprint(internship_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(employer_bp)
    app.register_blueprint(admin_bp)

    @app.route("/")
    def home():
        return redirect(url_for("auth.login"))

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
