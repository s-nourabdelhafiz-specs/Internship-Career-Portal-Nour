import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REQUIRED = [
    "app.py", "config.py", "requirements.txt",
    "models/__init__.py", "models/internship.py",
    "controllers/__init__.py", "controllers/internship_controller.py",
    "database/__init__.py", "database/db.py", "database/schema.sql", "database/seed.sql",
    "views/templates/_browse_header.html",
    "views/templates/internships.html",
    "views/templates/internship_details.html",
    "views/static/css/internships.css",
]


def test_required_files_exist_and_are_not_empty():
    for rel in REQUIRED:
        path = os.path.join(ROOT, rel)
        assert os.path.isfile(path), f"missing: {rel}"
        if not rel.endswith("__init__.py"):
            assert os.path.getsize(path) > 50, f"empty file: {rel}"


def test_no_project_module_imports_app():
    """Prevents circular imports: nothing except app.py may import app."""
    for folder in ("models", "controllers", "database"):
        for name in os.listdir(os.path.join(ROOT, folder)):
            if name.endswith(".py"):
                text = open(os.path.join(ROOT, folder, name), encoding="utf-8").read()
                assert "from app import" not in text and "import app\n" not in text, name


def test_only_database_db_opens_connections():
    for folder in ("models", "controllers"):
        for name in os.listdir(os.path.join(ROOT, folder)):
            if name.endswith(".py"):
                text = open(os.path.join(ROOT, folder, name), encoding="utf-8").read()
                assert "mysql.connector" not in text, f"{folder}/{name} opens its own connection"
