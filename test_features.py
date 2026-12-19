import contextlib
import os
import sqlite3
import sys
import tempfile
from datetime import date, timedelta
from unittest.mock import patch

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from flask import Flask  # noqa: E402

from controllers.employer_manage_controller import employer_mgmt_bp  # noqa: E402
from controllers.internship_controller import internship_bp  # noqa: E402
from controllers.shortlist_controller import shortlist_bp  # noqa: E402
from controllers.skills_controller import skills_bp  # noqa: E402
from models.company import validate_company  # noqa: E402
from models.internship import Internship  # noqa: E402
from models.posting import Posting, validate_posting  # noqa: E402
from models.shortlist import Shortlist  # noqa: E402
from models.skill import MAX_SKILLS, Skill, parse_skills  # noqa: E402


def _d(days):
    return (date.today() + timedelta(days=days)).isoformat()


def _make_db():
    path = tempfile.NamedTemporaryFile(suffix=".db", delete=False).name
    c = sqlite3.connect(path)
    c.executescript(f"""
    CREATE TABLE users(user_id INTEGER PRIMARY KEY, email TEXT);
    CREATE TABLE students(student_id INTEGER PRIMARY KEY, user_id INT, full_name TEXT, university TEXT,
        major TEXT, skills TEXT, cv_link TEXT);
    CREATE TABLE employers(employer_id INTEGER PRIMARY KEY, user_id INT, company_name TEXT, industry TEXT,
        website_url TEXT, logo_url TEXT, description TEXT);
    CREATE TABLE internships(posting_id INTEGER PRIMARY KEY, employer_id INT, title TEXT, description TEXT,
        requirements TEXT, location TEXT, work_type TEXT, industry TEXT, duration TEXT, stipend REAL,
        deadline TEXT, status TEXT);
    CREATE TABLE applications(application_id INTEGER PRIMARY KEY, student_id INT, posting_id INT,
        cover_letter TEXT, status TEXT, applied_at TEXT);
    INSERT INTO users VALUES (10,'s1@x.edu'),(11,'s2@x.edu'),(20,'a@abc.com'),(21,'b@xyz.com');
    INSERT INTO students VALUES (1,10,'Sara Ali','Zewail City','CS','Python, SQL','https://cv.example/1'),
                                (2,11,'Omar Hassan','Zewail City','AI',NULL,'https://cv.example/2');
    INSERT INTO employers VALUES (1,20,'ABC Company','Software','https://abc.example',NULL,'Studio'),
                                 (2,21,'XYZ Company','Software',NULL,NULL,'Cloud');
    INSERT INTO internships VALUES
      (1,1,'Frontend Intern','desc','R1','Cairo','On-site','Software','3 Months',5000,'{_d(30)}','Active'),
      (2,1,'Data Intern','desc','R2','Giza','Hybrid','Data','4 Months',4500,'{_d(20)}','Active'),
      (3,2,'Backend Intern','desc','R3','Cairo','Remote','Software','6 Months',6000,'{_d(25)}','Active'),
      (4,1,'Closed Intern','desc','R4','Cairo','On-site','Software','2 Months',3000,'{_d(10)}','Closed'),
      (5,1,'Suspended Intern','desc','R5','Cairo','On-site','Software','2 Months',3000,'{_d(10)}','Suspended');
    INSERT INTO applications VALUES
      (1,1,1,'Hello','Pending','{_d(-3)} 10:00:00'),
      (2,2,1,NULL,'Shortlisted','{_d(-2)} 11:00:00'),
      (3,1,3,'Hi','Pending','{_d(-1)} 09:00:00'),
      (4,1,4,NULL,'Withdrawn','{_d(-9)} 09:00:00'),
      (5,2,4,NULL,'Accepted','{_d(-8)} 09:00:00');
    """)
    c.commit(); c.close()
    return path


@contextlib.contextmanager
def use_db():
    path = _make_db()
    conn = lambda: sqlite3.connect(path)  # noqa: E731

    def q(sql, params=()):
        c = sqlite3.connect(path)
        try:
            return c.execute(sql, params).fetchall()
        finally:
            c.close()
    with patch("models._query.get_db_connection", conn), patch("models.internship.get_db_connection", conn):
        yield q


def make_client(role=None, uid=None):
    app = Flask(__name__, template_folder=os.path.join(ROOT, "templates"),
                static_folder=os.path.join(ROOT, "static"))
    app.config["SECRET_KEY"] = "test"

    app.context_processor(lambda: {"nav": {"browse": "/internships"}})
    for bp in (internship_bp, skills_bp, shortlist_bp, employer_mgmt_bp):
        app.register_blueprint(bp)
    client = app.test_client()
    if role:
        with client.session_transaction() as s:
            s["user_id"], s["role"], s["_csrf"] = uid, role, "tok"
    return client


def post(client, url, **data):
    data.setdefault("csrf_token", "tok")
    return client.post(url, data=data)


STUDENT = ("Student", 10)
EMP_A = ("Employer", 20)
EMP_B = ("Employer", 21)


def test_parse_skills_trims_and_dedupes():
    assert parse_skills(" Python,python ,SQL;; Figma\n") == ["Python", "SQL", "Figma"]
    assert parse_skills(None) == []


def test_skill_add_duplicate_invalid_and_remove():
    with use_db():
        r = Skill.add(10, "Node.js, C++, python, <script>, " + "x" * 41)
        assert r["added"] == ["Node.js", "C++"]
        assert r["duplicates"] == ["python"]
        assert len(r["invalid"]) == 2
        assert Skill.list_for_user(10) == ["Python", "SQL", "Node.js", "C++"]
        assert Skill.remove(10, " sql ") is True
        assert Skill.remove(10, "nothing") is False
        assert "SQL" not in Skill.list_for_user(10)


def test_skill_limit():
    with use_db():
        Skill.add(11, ",".join(f"s{i}" for i in range(MAX_SKILLS)))
        r = Skill.add(11, "one-more")
        assert r["limit_reached"] and r["added"] == []


def test_skill_pages_and_access_control():
    with use_db():
        c = make_client(*STUDENT)
        assert b"Python" in c.get("/student/skills").data
        r = post(c, "/student/skills/add", skill="Figma, Docker")
        assert r.status_code == 302
        page = c.get("/student/skills").data
        assert b"Figma" in page and b"Docker" in page
        assert c.post("/student/skills/add", data={"skill": "x"}).status_code == 400   # no CSRF
        assert make_client(*EMP_A).get("/student/skills").status_code == 403
        assert make_client().get("/student/skills").status_code == 401



def test_candidates_are_only_mine_and_shortlisted_first():
    with use_db():
        rows = Shortlist.list_candidates(20)
        assert [r["application_id"] for r in rows] == [2, 1, 5]          # shortlisted first, no withdrawn, none of B's
        assert [r["application_id"] for r in Shortlist.list_candidates(20, status="Pending")] == [1]
        assert [r["application_id"] for r in Shortlist.list_candidates(20, posting_id=4)] == [5]
        assert rows[0]["skill_list"] == [] and Shortlist.list_candidates(20)[1]["skill_list"] == ["Python", "SQL"]


def test_shortlist_transitions():
    with use_db() as q:
        assert Shortlist.shortlist(1, 20) == "ok"
        assert q("SELECT status FROM applications WHERE application_id=1")[0][0] == "Shortlisted"
        assert Shortlist.shortlist(1, 20) == "already"
        assert Shortlist.unshortlist(1, 20) == "ok"
        assert Shortlist.shortlist(4, 20) == "withdrawn"
        assert Shortlist.shortlist(5, 20) == "invalid"            # Accepted can't be shortlisted
        assert Shortlist.shortlist(3, 20) == "not_found"          # belongs to employer B
        assert q("SELECT status FROM applications WHERE application_id=3")[0][0] == "Pending"


def test_shortlist_pages_csrf_and_ownership():
    with use_db() as q:
        c = make_client(*EMP_A)
        page = c.get("/employer/shortlist").data
        assert b"Sara Ali" in page and b"Omar Hassan" in page and b"XYZ" not in page
        assert post(c, "/employer/applications/1/shortlist", f_posting="", f_status="").status_code == 302
        assert q("SELECT status FROM applications WHERE application_id=1")[0][0] == "Shortlisted"
        assert post(c, "/employer/applications/3/shortlist").status_code == 403
        assert c.post("/employer/applications/1/unshortlist", data={}).status_code == 400
        assert make_client(*STUDENT).get("/employer/shortlist").status_code == 403
        empty = c.get("/employer/shortlist?posting_id=2").data
        assert b"No candidates found" in empty



def test_company_validation():
    _, errors = validate_company({"company_name": " ", "website_url": "javascript:alert(1)", "logo_url": "ftp://x"})
    assert set(errors) == {"company_name", "website_url", "logo_url"}
    data, errors = validate_company({"company_name": " ABC ", "website_url": "https://abc.example"})
    assert not errors and data["company_name"] == "ABC"


def test_company_edit_saves_and_shows_errors():
    with use_db() as q:
        c = make_client(*EMP_A)
        assert b"ABC Company" in c.get("/employer/company").data
        bad = post(c, "/employer/company", company_name="", website_url="nope", industry="X", logo_url="", description="")
        assert bad.status_code == 200 and b"Company name is required." in bad.data and b"http://" in bad.data
        ok = post(c, "/employer/company", company_name="ABC Group", industry="Tech",
                  website_url="https://abc.example", logo_url="", description="New text")
        assert ok.status_code == 302
        assert q("SELECT company_name, industry FROM employers WHERE employer_id=1")[0] == ("ABC Group", "Tech")
        assert q("SELECT company_name FROM employers WHERE employer_id=2")[0][0] == "XYZ Company"
        assert make_client(*STUDENT).get("/employer/company").status_code == 403



def _form(**over):
    base = dict(title="Frontend Intern II", description="New desc", requirements="A\nB", location="Cairo",
                work_type="Hybrid", industry="Software", duration="4 Months", stipend="5500", deadline=_d(40))
    base.update(over)
    return base


def test_posting_validation():
    _, errors = validate_posting(_form(title="", work_type="Space", stipend="-5", deadline=_d(-1)))
    assert set(errors) == {"title", "work_type", "stipend", "deadline"}
    _, errors = validate_posting(_form(deadline="not-a-date", stipend="abc"))
    assert set(errors) == {"deadline", "stipend"}
    assert validate_posting(_form())[1] == {}


def test_edit_posting_flow():
    with use_db() as q:
        c = make_client(*EMP_A)
        page = c.get("/employer/postings/1/edit").data
        assert b"Frontend Intern" in page and b"5000.00" in page
        bad = post(c, "/employer/postings/1/edit", **_form(deadline=_d(-2)))
        assert bad.status_code == 200 and b"can&#39;t be in the past" in bad.data
        assert q("SELECT title FROM internships WHERE posting_id=1")[0][0] == "Frontend Intern"
        assert post(c, "/employer/postings/1/edit", **_form()).status_code == 302
        row = q("SELECT title, work_type, stipend, deadline FROM internships WHERE posting_id=1")[0]
        assert row[0] == "Frontend Intern II" and row[1] == "Hybrid" and float(row[2]) == 5500.0 and row[3] == _d(40)


def test_edit_posting_ownership_and_status_rules():
    with use_db() as q:
        c = make_client(*EMP_A)
        assert c.get("/employer/postings/3/edit").status_code == 403   
        assert post(c, "/employer/postings/3/edit", **_form()).status_code == 403
        assert q("SELECT title FROM internships WHERE posting_id=3")[0][0] == "Backend Intern"
        assert c.get("/employer/postings/999/edit").status_code == 404
        assert c.get("/employer/postings/4/edit").status_code == 302          # closed -> not editable
        assert c.get("/employer/postings/5/edit").status_code == 302          # suspended by admin
        assert make_client(*STUDENT).get("/employer/postings/1/edit").status_code == 403


def test_close_hides_posting_from_students():
    with use_db() as q:
        c = make_client(*EMP_A)
        assert "Frontend Intern" in [r["title"] for r in Internship.find_active()]
        assert post(c, "/employer/postings/1/close").status_code == 302
        assert q("SELECT status FROM internships WHERE posting_id=1")[0][0] == "Closed"
        assert "Frontend Intern" not in [r["title"] for r in Internship.find_active()]
        assert post(c, "/employer/postings/3/close").status_code == 403
        assert q("SELECT status FROM internships WHERE posting_id=3")[0][0] == "Active"


def test_delete_without_applications_removes_row():
    with use_db() as q:
        c = make_client(*EMP_A)
        assert b"no applications" in c.get("/employer/postings/2/delete").data
        assert post(c, "/employer/postings/2/delete").status_code == 302
        assert q("SELECT COUNT(*) FROM internships WHERE posting_id=2")[0][0] == 0


def test_delete_with_applications_closes_instead_and_keeps_history():
    with use_db() as q:
        c = make_client(*EMP_A)
        assert b"closed" in c.get("/employer/postings/1/delete").data
        assert post(c, "/employer/postings/1/delete").status_code == 302
        assert q("SELECT status FROM internships WHERE posting_id=1")[0][0] == "Closed"
        assert q("SELECT COUNT(*) FROM applications WHERE posting_id=1")[0][0] == 2     # history intact


def test_delete_rules_ownership_suspended_and_csrf():
    with use_db() as q:
        c = make_client(*EMP_A)
        assert post(c, "/employer/postings/3/delete").status_code == 403
        assert q("SELECT COUNT(*) FROM internships WHERE posting_id=3")[0][0] == 1
        assert Posting.delete(5, 20) == "blocked"
        assert Posting.delete(4, 20) == "kept_closed"                          # closed and has applications
        assert c.post("/employer/postings/2/delete", data={}).status_code == 400
        assert q("SELECT COUNT(*) FROM internships WHERE posting_id=2")[0][0] == 1


def test_my_postings_page():
    with use_db():
        page = make_client(*EMP_A).get("/employer/postings").data
        assert b"Frontend Intern" in page and b"Backend Intern" not in page
        assert b"/employer/postings/1/edit" in page and b"/employer/postings/4/edit" not in page
