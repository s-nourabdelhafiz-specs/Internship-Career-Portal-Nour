from flask import Flask
from controllers.student_controller import student_bp
from controllers.employer_controller import employer_bp

app = Flask(__name__, template_folder="views/templates", static_folder="views/static")
app.secret_key = "secret_key"

app.register_blueprint(student_bp)
app.register_blueprint(employer_bp)

if __name__ == "__main__":
    app.run(debug=True)