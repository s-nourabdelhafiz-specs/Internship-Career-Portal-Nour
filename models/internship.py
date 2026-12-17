from datetime import date
from db import get_db_connection

_OPEN_CONDITION = "i.status = 'Active' AND i.deadline >= CURDATE()"

_LIST_COLUMNS = """
    i.posting_id, i.title, i.location, i.work_type, i.industry,
    i.duration, i.stipend, i.deadline,
    e.company_name, e.logo_url
"""


def _escape_like(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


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
    def _fetch_all(sql, params):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def find_active(keyword=None, location=None, work_type=None,
                    industry=None, duration=None):
        sql = (
            f"SELECT {_LIST_COLUMNS} "
            "FROM internships i JOIN employers e ON e.employer_id = i.employer_id "
            f"WHERE {_OPEN_CONDITION}"
        )
        params = []

        if keyword:
            like = f"%{_escape_like(keyword.strip())}%"
            sql += (
                " AND (i.title LIKE %s OR e.company_name LIKE %s"
                " OR i.description LIKE %s)"
            )
            params += [like, like, like]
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
        return Internship._fetch_all(sql, params)

    @staticmethod
    def get_filter_options():
        options = {}
        for key, column in (
            ("locations", "location"),
            ("work_types", "work_type"),
            ("industries", "industry"),
            ("durations", "duration"),
        ):
            rows = Internship._fetch_all(
                f"SELECT DISTINCT i.{column} AS value FROM internships i "
                f"WHERE {_OPEN_CONDITION} AND i.{column} IS NOT NULL "
                f"AND i.{column} <> '' ORDER BY i.{column}",
                [],
            )
            options[key] = [r["value"] for r in rows]
        return options

    @staticmethod
    def get_by_id(posting_id):
        sql = (
            "SELECT i.posting_id, i.title, i.description, i.requirements, "
            "i.location, i.work_type, i.industry, i.duration, i.stipend, "
            "i.deadline, i.status, "
            f"({_OPEN_CONDITION}) AS is_open, "
            "e.company_name, e.logo_url, e.website_url, "
            "e.description AS company_description, u.email AS contact_email "
            "FROM internships i "
            "JOIN employers e ON e.employer_id = i.employer_id "
            "JOIN users u ON u.user_id = e.user_id "
            "WHERE i.posting_id = %s"
        )
        rows = Internship._fetch_all(sql, [posting_id])
        return rows[0] if rows else None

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
        if not deadline or str(deadline) < str(date.today()):
            return False, "Deadline must be in the future."
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            query = """
                INSERT INTO internships
                (employer_id, title, description, requirements, location, work_type, industry, duration, stipend, deadline, status)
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
        rows = Internship._fetch_all(
            "SELECT * FROM internships WHERE employer_id = %s ORDER BY created_at DESC",
            (employer_id,),
        )
        return [Internship(**row) for row in rows]

    @staticmethod
    def verify_ownership(posting_id, employer_id):
        rows = Internship._fetch_all(
            "SELECT posting_id FROM internships WHERE posting_id = %s AND employer_id = %s",
            (posting_id, employer_id),
        )
        return len(rows) > 0
    def save_internship(student_id, posting_id):
        conn = get_db_connection()
        conn.execute(
        'INSERT INTO SavedInternships (studentID, postingID) VALUES (?, ?)',
        (student_id, posting_id)
    )
        conn.commit()
        conn.close()

def get_saved_internships(student_id):
    conn = get_db_connection()
    sql = 'SELECT i.* FROM Internships i JOIN SavedInternships s ON i.postingID = s.postingID WHERE s.studentID = ?'
    items = conn.execute(sql, (student_id,)).fetchall()
    conn.close()
    return items