
import logging
import sqlite3
from datetime import date, datetime

from repositories.internship_repository import (
    get_all_internships as get_all_internships_repository,
    update_internship_status as update_internship_status_repository,
    find_active_internships,
    get_internship_filter_options,
    get_internship_by_id,
    get_internships_by_employer,
    verify_internship_ownership,
    create_internship,
    save_internship as save_internship_repository,
    get_saved_internships as get_saved_internships_repository,
)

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


def _is_sqlite(conn):
    return isinstance(conn, sqlite3.Connection)


def _prepare_sql(conn, sql):
    if _is_sqlite(conn):
        sql = sql.replace("%s", "?")
        sql = sql.replace("CURDATE()", "DATE('now')")

    return sql


def _fetch_all(sql, params=None):
    conn = get_db_connection()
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


def fetch_all(sql, params=None):
    return _fetch_all(sql, params)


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
        return fetch_all(sql, params)

    @staticmethod
    def find_active(
        keyword=None,
        location=None,
        work_type=None,
        industry=None,
        duration=None,
    ):
        rows = find_active_internships(
            keyword=keyword,
            location=location,
            work_type=work_type,
            industry=industry,
            duration=duration,
            query_executor=fetch_all,
        )

        for row in rows:
            row["deadline"] = _to_date(row["deadline"])

        return rows

    @staticmethod
    def get_filter_options():
        return get_internship_filter_options(
            connection_factory=get_db_connection
        )

    @staticmethod
    def get_by_id(posting_id):
        row = get_internship_by_id(
            posting_id,
            connection_factory=get_db_connection,
        )

        if not row:
            return None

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

        return create_internship(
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
            connection_factory=get_db_connection,
        )

    @staticmethod
    def get_by_employer(employer_id):
        rows = get_internships_by_employer(
            employer_id,
            connection_factory=get_db_connection,
        )

        return [Internship(**row) for row in rows]

    @staticmethod
    def verify_ownership(posting_id, employer_id):
        return verify_internship_ownership(
            posting_id,
            employer_id,
            connection_factory=get_db_connection,
        )


def get_all_internships():
    return get_all_internships_repository(
        connection_factory=get_db_connection
    )


def update_internship_status(posting_id, status):
    return update_internship_status_repository(
        posting_id,
        status,
        connection_factory=get_db_connection
    )


def save_internship(student_id, posting_id):
    return save_internship_repository(
        student_id,
        posting_id,
        connection_factory=get_db_connection,
    )


def get_saved_internships(student_id):
    return get_saved_internships_repository(
        student_id,
        connection_factory=get_db_connection,
    )
