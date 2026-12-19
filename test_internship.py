
"""FR-05..FR-08 tests. Uses an in-memory-style SQLite file with the project's snake_case
table names, so the real SQL in models/internship.py is executed (no MySQL needed)."""

import os
import sqlite3
import sys
import tempfile
import logging
from datetime import date, timedelta
from unittest.mock import patch, MagicMock

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from flask import Flask, Blueprint

from controllers.internship_controller import internship_bp
from models.internship import Internship


def _d(days):
    return (date.today() + timedelta(days=days)).isoformat()


def _make_db():
    path = tempfile.NamedTemporaryFile(suffix=".db", delete=False).name
    c = sqlite3.connect(path)

    c.executescript("""
    CREATE TABLE users(user_id INTEGER PRIMARY KEY, email TEXT);
    CREATE TABLE employers(
        employer_id INTEGER PRIMARY KEY,
        user_id INT,
        company_name TEXT,
        logo_url TEXT,
        website_url TEXT,
        description TEXT
    );
    CREATE TABLE internships(
        posting_id INTEGER PRIMARY KEY,
        employer_id INT,
        title TEXT,
        description TEXT,
        requirements TEXT,
        location TEXT,
        work_type TEXT,
        industry TEXT,
        duration TEXT,
        stipend REAL,
        deadline TEXT,
        status TEXT
    );

    INSERT INTO users VALUES (1,'hr@abc.com'),(2,'hr@xyz.com');

    INSERT INTO employers VALUES
        (1,1,'ABC Company',NULL,'https://abc.example','Studio'),
        (2,2,'XYZ Company',NULL,NULL,'Cloud');
    """)

    rows = [
        (1, "Frontend Developer Intern", "Cairo", "On-site", "Software", _d(30), "Active"),
        (2, "Backend Developer Intern", "Alexandria", "Hybrid", "Software", _d(20), "Active"),
        (2, "UI/UX Design Intern", "Cairo", "Remote", "Design", _d(10), "Active"),
        (1, "Closed Intern", "Cairo", "On-site", "Software", _d(10), "Closed"),
        (2, "Expired Intern", "Cairo", "Remote", "Design", _d(-3), "Active"),
    ]

    for emp, title, loc, wt, ind, dl, st in rows:
        c.execute(
            "INSERT INTO internships(employer_id,title,description,requirements,location,"
            "work_type,industry,duration,stipend,deadline,status) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (emp, title, "desc", "Req A\nReq B", loc, wt, ind, "3 Months", 5000, dl, st)
        )

    c.execute(
        "INSERT INTO internships(employer_id,title,description,requirements,location,"
        "work_type,industry,duration,stipend,deadline,status) "
        "VALUES (1,'No Deadline Intern','d','R','Cairo',"
        "'Remote','Software','3 Months',NULL,NULL,'Active')"
    )

    c.commit()
    c.close()
    return path


DB = _make_db()


def _conn():
    return sqlite3.connect(DB)


def _titles(**kw):
    with patch("models.internship.get_db_connection", _conn):
        return [r["title"] for r in Internship.find_active(**kw)]


def _client():
    app = Flask(
        __name__,
        template_folder=os.path.join(ROOT, "templates"),
        static_folder=os.path.join(ROOT, "static")
    )
    app.config["SECRET_KEY"] = "t"
    app.register_blueprint(internship_bp)
    return app.test_client()


def _client_with_student_routes():
    app = Flask(
        __name__,
        template_folder=os.path.join(ROOT, "templates"),
        static_folder=os.path.join(ROOT, "static")
    )
    app.config["SECRET_KEY"] = "t"
    app.register_blueprint(internship_bp)

    student = Blueprint("student", __name__)

    @student.route("/student/apply/<int:posting_id>")
    def apply_internship(posting_id):
        return "apply"

    app.register_blueprint(student)
    return app.test_client()


def test_browse_returns_only_active_unexpired():
    t = _titles()
    assert len(t) == 3
    assert "Closed Intern" not in t
    assert "Expired Intern" not in t


def test_search_by_title():
    assert _titles(keyword="frontend") == ["Frontend Developer Intern"]


def test_search_by_company_name():
    assert set(_titles(keyword="XYZ")) == {
        "Backend Developer Intern",
        "UI/UX Design Intern"
    }


def test_each_filter_separately():
    assert len(_titles(location="Cairo")) == 2
    assert _titles(work_type="Hybrid") == ["Backend Developer Intern"]
    assert len(_titles(industry="Software")) == 2


def test_search_combined_with_filters():
    assert _titles(
        keyword="XYZ",
        location="Cairo",
        work_type="Remote",
        industry="Design"
    ) == ["UI/UX Design Intern"]

    assert _titles(keyword="ABC", location="Alexandria") == []


def test_sql_injection_is_harmless():
    assert _titles(keyword="'; DROP TABLE internships; --") == []
    assert len(_titles()) == 3


def test_details_open_and_closed():
    with patch("models.internship.get_db_connection", _conn):
        open_row = Internship.get_by_id(1)
        closed = Internship.get_by_id(4)
        expired = Internship.get_by_id(5)
        missing = Internship.get_by_id(999)

    assert open_row["company_name"] == "ABC Company"
    assert open_row["contact_email"] == "hr@abc.com"
    assert open_row["is_open"] is True
    assert closed["is_open"] is False
    assert expired["is_open"] is False
    assert missing is None


def test_pages_render_and_show_selected_values():
    c = _client()

    with patch("models.internship.get_db_connection", _conn):
        r = c.get(
            "/internships?q=XYZ&location=Cairo&work_type=Remote&industry=Design"
        )

        assert r.status_code == 200
        assert b"UI/UX Design Intern" in r.data
        assert b'value="XYZ"' in r.data
        assert b"View details" in r.data

        r = c.get("/internships/1")

        assert r.status_code == 200
        assert b"Req A" in r.data
        assert b"All internships" in r.data


def test_empty_results_message_and_closed_redirect():
    c = _client()

    with patch("models.internship.get_db_connection", _conn):
        r = c.get("/internships?q=nothingmatches")
        assert r.status_code == 200
        assert b"No internships found" in r.data

        r = c.get("/internships/4")
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/internships")

        r = c.get("/internships/999")
        assert r.status_code == 302


def test_templates_not_empty():
    for f in (
        "internships.html",
        "internship_details.html",
        "_browse_header.html"
    ):
        assert os.path.getsize(os.path.join(ROOT, "templates", f)) > 200, f


def test_apply_button_uses_student_route_when_it_exists():
    c = _client_with_student_routes()

    with c.session_transaction() as s:
        s["user_id"], s["role"] = 1, "Student"

    with patch("models.internship.get_db_connection", _conn):
        r = c.get("/internships/1")

    assert b'href="/student/apply/1"' in r.data


def test_apply_and_header_do_not_crash_when_teammate_routes_missing():
    c = _client()

    with c.session_transaction() as s:
        s["user_id"], s["role"] = 1, "Student"

    with patch("models.internship.get_db_connection", _conn):
        r = c.get("/internships/1")

    assert r.status_code == 200
    assert b"Applications are not open yet" in r.data
    assert b'href="/login"' not in r.data
    assert b'href="/faq"' not in r.data


def test_missing_deadline_is_handled():
    c = _client()

    with patch("models.internship.get_db_connection", _conn):
        row = Internship.get_by_id(6)

        assert row["deadline"] is None
        assert row["is_open"] is True

        r = c.get("/internships/6")

    assert r.status_code == 200
    assert b"No deadline" in r.data


def test_database_errors_are_logged_and_user_sees_friendly_message(caplog):
    def boom():
        raise RuntimeError("db down")

    c = _client()

    with caplog.at_level(logging.ERROR), patch(
        "models.internship.get_db_connection", boom
    ):
        r = c.get("/internships")

    assert r.status_code == 200
    assert b"couldn" in r.data
    assert b"Traceback" not in r.data
    assert any(
        "Could not load internships" in m for m in caplog.messages
    )


def test_cursor_and_connection_are_closed():
    conn, cur = MagicMock(), MagicMock()
    conn.cursor.return_value = cur
    cur.fetchall.return_value = []

    with patch("models.internship.get_db_connection", return_value=conn):
        Internship.find_active()

    cur.close.assert_called_once()
    conn.close.assert_called_once()


def test_connection_closed_even_when_query_fails():
    conn, cur = MagicMock(), MagicMock()
    conn.cursor.return_value = cur
    cur.execute.side_effect = RuntimeError("bad sql")

    with patch("models.internship.get_db_connection", return_value=conn):
        try:
            Internship.find_active()
        except RuntimeError:
            pass

    cur.close.assert_called_once()
    conn.close.assert_called_once()
