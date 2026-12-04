from flask import Flask

from config import Config
from internship_controller import internship_bp

app = Flask(__name__,
            template_folder="views/templates",
            static_folder="views/static")
app.config.from_object(Config)

app.register_blueprint(internship_bp)
# app.register_blueprint(auth_bp)
# app.register_blueprint(student_bp)
# app.register_blueprint(employer_bp)


@app.route("/")
def home():
    from flask import redirect, url_for
    return redirect(url_for("internship.browse"))


if __name__ == "__main__":
    app.run(debug=True)