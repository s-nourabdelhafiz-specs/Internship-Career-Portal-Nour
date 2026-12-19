
import logging
import sqlite3

from db import get_db_connection

log = logging.getLogger(__name__)


def _prepare_sql(conn, sql):
    if isinstance(conn, sqlite3.Connection):
        sql = sql.replace("%s", "?")
        sql = sql.replace("CURDATE()", "DATE('now')")

    return sql


def fetch_all(sql, params=None, connection_factory=None):
    factory = connection_factory or get_db_connection
    conn = factory()
    cursor = None

    try:
        try:
            cursor = conn.cursor(dictionary=True)
        except TypeError:
            cursor = conn.cursor()

        cursor.execute(_prepare_sql(conn, sql), params or ())
        rows = cursor.fetchall()

        if rows and not isinstance(rows[0], dict):
            columns = [column[0] for column in cursor.description]
            rows = [dict(zip(columns, row)) for row in rows]

        return rows

    except Exception:
        log.exception("Database error while running internship query")
        raise

    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def get_all_internships(connection_factory=None):
    return fetch_all(
        """
        SELECT *
        FROM internships
        ORDER BY posting_id DESC
        """,
        connection_factory=connection_factory,
    )


def update_internship_status(posting_id, status, connection_factory=None):
    factory = connection_factory or get_db_connection
    conn = factory()
    cursor = None

    try:
        cursor = conn.cursor()

        cursor.execute(
            _prepare_sql(
                conn,
                """
                UPDATE internships
                SET status = %s
                WHERE posting_id = %s
                """
            ),
            (status, posting_id),
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def get_internships_by_employer(employer_id, connection_factory=None):
    return fetch_all(
        """
        SELECT *
        FROM internships
        WHERE employer_id = %s
        ORDER BY posting_id DESC
        """,
        (employer_id,),
        connection_factory=connection_factory,
    )


def verify_internship_ownership(
    posting_id,
    employer_id,
    connection_factory=None,
):
    rows = fetch_all(
        """
        SELECT posting_id
        FROM internships
        WHERE posting_id = %s AND employer_id = %s
        """,
        (posting_id, employer_id),
        connection_factory=connection_factory,
    )

    return len(rows) > 0


def _escape_like(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def find_active_internships(
    keyword=None,
    location=None,
    work_type=None,
    industry=None,
    duration=None,
    connection_factory=None,
    query_executor=None,
):
    sql = """
        SELECT i.posting_id, i.title, i.location, i.work_type,
               i.industry, i.duration, i.stipend, i.deadline,
               e.company_name, e.logo_url
        FROM internships i
        JOIN employers e ON e.employer_id = i.employer_id
        WHERE i.status = 'Active'
          AND i.deadline IS NOT NULL
          AND i.deadline >= CURDATE()
    """

    params = []

    if keyword and keyword.strip():
        like = f"%{_escape_like(keyword.strip())}%"
        sql += """
            AND (
                i.title LIKE %s
                OR e.company_name LIKE %s
                OR i.description LIKE %s
            )
        """
        params.extend([like, like, like])

    if location and location.strip():
        sql += " AND LOWER(TRIM(i.location)) = LOWER(%s)"
        params.append(location.strip())

    if work_type and work_type.strip():
        sql += " AND LOWER(TRIM(i.work_type)) = LOWER(%s)"
        params.append(work_type.strip())

    if industry and industry.strip():
        sql += " AND LOWER(TRIM(i.industry)) = LOWER(%s)"
        params.append(industry.strip())

    if duration and duration.strip():
        sql += " AND LOWER(TRIM(i.duration)) = LOWER(%s)"
        params.append(duration.strip())

    sql += " ORDER BY i.deadline ASC, i.posting_id DESC"

    executor = query_executor or (
        lambda query, values: fetch_all(
            query,
            values,
            connection_factory=connection_factory,
        )
    )

    return executor(sql, params)


def get_internship_filter_options(connection_factory=None):
    options = {}

    options["locations"] = [
        "Cairo", "New Cairo", "Nasr City", "Heliopolis", "Maadi",
        "Zamalek", "Downtown Cairo", "6th of October", "Sheikh Zayed",
        "Giza", "Dokki", "Mohandessin", "Haram", "Faisal",
        "Alexandria", "Mansoura", "Tanta", "Zagazig", "Ismailia",
        "Port Said", "Suez", "Damietta", "Banha", "Fayoum",
        "Minya", "Assiut", "Sohag", "Qena", "Luxor", "Aswan"
    ]

    for key, column in (
        ("work_types", "work_type"),
        ("industries", "industry"),
        ("durations", "duration"),
    ):
        sql = f"""
            SELECT DISTINCT i.{column} AS value
            FROM internships i
            WHERE i.status = 'Active'
              AND i.deadline IS NOT NULL
              AND i.deadline >= CURDATE()
              AND i.{column} IS NOT NULL
              AND i.{column} <> ''
            ORDER BY i.{column}
        """

        rows = fetch_all(sql, connection_factory=connection_factory)
        options[key] = [row["value"] for row in rows]

    return options


def get_internship_by_id(posting_id, connection_factory=None):
    rows = fetch_all(
        """
        SELECT i.posting_id, i.employer_id, i.title,
               i.description, i.requirements,
               i.location, i.work_type, i.industry,
               i.duration, i.stipend, i.deadline, i.status,
               e.company_name, e.logo_url, e.website_url,
               e.description AS company_description,
               u.email AS contact_email
        FROM internships i
        JOIN employers e ON e.employer_id = i.employer_id
        LEFT JOIN users u ON u.user_id = e.user_id
        WHERE i.posting_id = %s
        """,
        [posting_id],
        connection_factory=connection_factory,
    )

    return rows[0] if rows else None

def create_internship(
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
    connection_factory=None,
):
    factory = connection_factory or get_db_connection
    conn = factory()
    cursor = None

    try:
        cursor = conn.cursor()
        cursor.execute(
            _prepare_sql(
                conn,
                """
                INSERT INTO internships
                (
                    employer_id, title, description, requirements,
                    location, work_type, industry, duration,
                    stipend, deadline, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Active')
                """
            ),
            (
                employer_id, title, description, requirements,
                location, work_type, industry, duration,
                stipend, deadline,
            ),
        )
        conn.commit()
        return True, "Internship posted successfully."

    except Exception as exc:
        conn.rollback()
        return False, f"Failed to post internship: {exc}"

    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def save_internship(student_id, posting_id, connection_factory=None):
    factory = connection_factory or get_db_connection
    conn = factory()
    cursor = None

    try:
        cursor = conn.cursor()
        cursor.execute(
            _prepare_sql(
                conn,
                """
                INSERT INTO saved_internships (student_id, posting_id)
                VALUES (%s, %s)
                """
            ),
            (student_id, posting_id),
        )
        conn.commit()
        return True, "Internship saved successfully."

    except Exception as exc:
        conn.rollback()
        if "Duplicate entry" in str(exc) or "UNIQUE" in str(exc):
            return False, "This internship is already saved."
        raise

    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def get_saved_internships(student_id, connection_factory=None):
    return fetch_all(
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
        connection_factory=connection_factory,
    )
