
import logging
from datetime import date, datetime

from db import get_db_connection

log = logging.getLogger(__name__)


def _today():
    return date.today()


def _to_date(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()


def _escape_like(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _fetch_all(sql, params=None):
    conn = get_db_connection()
    cursor = None

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params or ())
        return cursor.fetchall()
    except Exception:
        log.exception("Database error while running internship query")
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


class Internship:

    def __init__(
        self,
        posting_id,
        employer_id,
        title,
        description,
        requirements,
        location,
        work_type,
        industry,
        duration,
        stipend,
        deadline,
        status,
        created_at=None,
    ):
        self.posting_id = posting_id
        self.employer_id = employer_id
        self.title = title
        self.description = description
        self.requirements = requirements
        self.location = location
        self.work_type = work_type
        self.industry = industry
        self.duration = duration
        self.stipend = stipend
        self.deadline = deadline
        self.status = status
        self.created_at = created_at

    @staticmethod
    def _fetch_all(sql, params=None):
        return _fetch_all(sql, params)

    @staticmethod
    def find_active(
        keyword=None,
        location=None,
        work_type=None,
        industry=None,
        duration=None
    ):
        sql = """
            SELECT i.posting_id, i.title, i.location, i.work_type,
                   i.industry, i.duration, i.stipend, i.deadline,
                   e.company_name, e.logo_url
            FROM internships i
            JOIN employers e ON e.employer_id = i.employer_id
            WHERE LOWER(i.status) = 'active'
              AND i.deadline >= %s
        """

        params = [_today()]

        if keyword:
            like = f"%{_escape_like(keyword.strip())}%"
            sql += """
                AND (
                    i.title LIKE %s
                    OR e.company_name LIKE %s
                    OR i.description LIKE %s
                )
            """
            params.extend([like, like, like])

        if location:
            sql += " AND i.location = %s"
            params.append(location)

        if work_type:
            sql += " AND i.work_type = %s"
            params.append(work_type)

        if industry:
            sql += " AND i.industry = %s"
            params.append(industry)

        if duration:
            sql += " AND i.duration = %s"
            params.append(duration)

        sql += " ORDER BY i.deadline ASC, i.posting_id DESC"

        rows = _fetch_all(sql, params)

        for row in rows:
            row["deadline"] = _to_date(row["deadline"])

        return rows

    @staticmethod
    def get_filter_options():
        options = {}

        for key, column in (
            ("locations", "location"),
            ("work_types", "work_type"),
            ("industries", "industry"),
            ("durations", "duration"),
        ):
            sql = f"""
                SELECT DISTINCT i.{column} AS value
                FROM internships i
                WHERE LOWER(i.status) = 'active'
                  AND i.deadline >= %s
                  AND i.{column} IS NOT NULL
                  AND i.{column} <> ''
                ORDER BY i.{column}
            """

            rows = _fetch_all(sql, [_today()])
            options[key] = [row["value"] for row in rows]

        return options

    @staticmethod
    def get_by_id(posting_id):
        sql = """
            SELECT i.posting_id, i.title, i.description, i.requirements,
                   i.location, i.work_type, i.industry, i.duration,
                   i.stipend, i.deadline, i.status,
                   e.company_name, e.logo_url, e.website_url,
                   e.description AS company_description,
                   u.email AS contact_email
            FROM internships i
            JOIN employers e ON e.employer_id = i.employer_id
            LEFT JOIN users u ON u.user_id = e.user_id
            WHERE i.posting_id = %s
        """

        rows = _fetch_all(sql, [posting_id])

        if not rows:
            return None

        row = rows[0]
        row["deadline"] = _to_date(row["deadline"])

        not_expired = (
            row["deadline"] is None
            or row["deadline"] >= date.today()
        )

        row["is_open"] = (
            str(row["status"]).lower() == "active"
            and not_expired
        )

        return row

    @staticmethod
    def create(
        employer_id,
        title,
        description,
        requirements,
        location,
        work_type,
        duration,
        stipend,
        deadline,
        industry,
    ):
        if not deadline or _to_date(deadline) < date.today():
            return False, "Deadline must be in the future."

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            query = """
                INSERT INTO internships
                (
                    employer_id, title, description, requirements,
                    location, work_type, industry, duration,
                    stipend, deadline, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Active')
            """

            cursor.execute(
                query,
                (
                    employer_id,
                    title,
                    description,
                    requirements,
                    location,
                    work_type,
                    industry,
                    duration,
                    stipend,
                    deadline,
                ),
            )

            conn.commit()
            return True, "Internship posted successfully."

        except Exception as exc:
            conn.rollback()
            return False, f"Failed to post internship: {exc}"

        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_by_employer(employer_id):
        rows = _fetch_all(
            """
            SELECT *
            FROM internships
            WHERE employer_id = %s
            ORDER BY created_at DESC
            """,
            (employer_id,),
        )

        return [Internship(**row) for row in rows]

    @staticmethod
    def verify_ownership(posting_id, employer_id):
        rows = _fetch_all(
            """
            SELECT posting_id
            FROM internships
            WHERE posting_id = %s AND employer_id = %s
            """,
            (posting_id, employer_id),
        )
        return len(rows) > 0


def save_internship(student_id, posting_id):
    conn = get_db_connection()
    cursor = None

    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO saved_internships (student_id, posting_id) VALUES (%s, %s)",
            (student_id, posting_id),
        )
        conn.commit()
        return True, "Internship saved successfully."

    except Exception as exc:
        if conn:
            conn.rollback()

        if "Duplicate entry" in str(exc) or "UNIQUE" in str(exc):
            return False, "This internship is already saved."

        raise

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_saved_internships(student_id):
    conn = get_db_connection()
    cursor = None

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT i.posting_id, i.title, i.location, i.work_type,
                   i.industry, i.duration, i.stipend, i.deadline,
                   e.company_name, s.created_at AS saved_at
            FROM saved_internships s
            JOIN internships i ON i.posting_id = s.posting_id
            LEFT JOIN employers e ON e.employer_id = i.employer_id
            WHERE s.student_id = %s
            ORDER BY s.created_at DESC
            """,
            (student_id,),
        )
        return cursor.fetchall()

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_all_internships():
    conn = get_db_connection()
    items = conn.execute('SELECT * FROM Internships').fetchall()
    conn.close()
    return items


def update_internship_status(posting_id, status):
    conn = get_db_connection()
    conn.execute(
        'UPDATE Internships SET status = ? WHERE postingID = ?',
        (status, posting_id)
    )
    conn.commit()
    conn.close()
