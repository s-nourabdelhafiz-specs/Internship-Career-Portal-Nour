"""Internship model - FR-05 Browse, FR-06 Search, FR-07 Filter, FR-08 View Details.

Uses the project's existing connection function: db.get_db_connection().
Tables/columns (existing project database, snake_case):
  internships(posting_id, employer_id, title, description, requirements, location,
              work_type, industry, duration, stipend, deadline, status)
  employers(employer_id, user_id, company_name, logo_url, website_url, description)
  users(user_id, email)
All queries are parameterized (NFR-04).
"""
import logging
from datetime import date, datetime

from db import get_db_connection

log = logging.getLogger(__name__)

# Browse shows only Active postings whose deadline has not passed (UC-02).
_OPEN = "LOWER(i.status) = 'active' AND i.deadline >= %s"

_LIST_SQL = (
    "SELECT i.posting_id, i.title, i.location, i.work_type, i.industry, "
    "i.duration, i.stipend, i.deadline, e.company_name, e.logo_url "
    "FROM internships i JOIN employers e ON e.employer_id = i.employer_id "
    f"WHERE {_OPEN}"
)


def _today():
    return date.today().isoformat()


def _to_date(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()


def _fetch_all(sql, params):
    """Run a SELECT. Always closes the cursor AND the connection; logs DB errors
    and re-raises so the controller can show a friendly message."""
    conn = get_db_connection()
    cur = None
    try:
        if conn.__class__.__module__.startswith("sqlite3"):  # also works with SQLite
            import sqlite3
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(sql.replace("%s", "?"), params)
            return [dict(r) for r in cur.fetchall()]
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall()
    except Exception:
        log.exception("Database error while running internship query")
        raise
    finally:
        if cur is not None:
            try:
                cur.close()
            except Exception:
                log.warning("Could not close cursor", exc_info=True)
        conn.close()


class Internship:
    # ---------- FR-05 / FR-06 / FR-07 ----------
    @staticmethod
    def find_active(keyword=None, location=None, work_type=None, industry=None):
        """Browse (no args), search by title/company (keyword), and filter by
        location / work_type / industry. Search and filters combine with AND."""
        sql = _LIST_SQL
        params = [_today()]
        if keyword:
            like = f"%{keyword.strip()}%"
            sql += " AND (i.title LIKE %s OR e.company_name LIKE %s)"
            params += [like, like]
        if location:
            sql += " AND i.location = %s"
            params.append(location)
        if work_type:
            sql += " AND i.work_type = %s"
            params.append(work_type)
        if industry:
            sql += " AND i.industry = %s"
            params.append(industry)
        sql += " ORDER BY i.deadline ASC, i.posting_id DESC"
        rows = _fetch_all(sql, params)
        for r in rows:
            r["deadline"] = _to_date(r["deadline"])
        return rows

    @staticmethod
    def get_filter_options():
        options = {}
        for key, column in (("locations", "location"),
                            ("work_types", "work_type"),
                            ("industries", "industry")):
            rows = _fetch_all(
                f"SELECT DISTINCT i.{column} AS value FROM internships i "
                f"WHERE {_OPEN} AND i.{column} IS NOT NULL AND i.{column} <> '' "
                f"ORDER BY i.{column}", [_today()])
            options[key] = [r["value"] for r in rows]
        return options

    # ---------- FR-08 ----------
    @staticmethod
    def get_by_id(posting_id):
        """Full posting + company info, or None. `is_open` = Active and not expired."""
        rows = _fetch_all(
            "SELECT i.posting_id, i.title, i.description, i.requirements, i.location, "
            "i.work_type, i.industry, i.duration, i.stipend, i.deadline, i.status, "
            "e.company_name, e.logo_url, e.website_url, "
            "e.description AS company_description, u.email AS contact_email "
            "FROM internships i "
            "JOIN employers e ON e.employer_id = i.employer_id "
            "LEFT JOIN users u ON u.user_id = e.user_id "
            "WHERE i.posting_id = %s", [posting_id])
        if not rows:
            return None
        row = rows[0]
        row["deadline"] = _to_date(row["deadline"])
        # No deadline = never expires; otherwise it must not have passed.
        not_expired = row["deadline"] is None or row["deadline"] >= date.today()
        row["is_open"] = str(row["status"]).lower() == "active" and not_expired
        return row
