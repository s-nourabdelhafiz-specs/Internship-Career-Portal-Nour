
import logging
import sqlite3

from db import get_db_connection

log = logging.getLogger(__name__)


def _prepare_sql(conn, sql):
    if isinstance(conn, sqlite3.Connection):
        sql = sql.replace("%s", "?")
        sql = sql.replace("CURDATE()", "DATE('now')")

    return sql


def fetch_all(sql, params=None):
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


def get_all_internships():
    return fetch_all(
        """
        SELECT *
        FROM internships
        ORDER BY posting_id DESC
        """
    )


def update_internship_status(posting_id, status):
    conn = get_db_connection()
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


def get_internships_by_employer(employer_id):
    return fetch_all(
        """
        SELECT *
        FROM internships
        WHERE employer_id = %s
        ORDER BY posting_id DESC
        """,
        (employer_id,),
    )


def verify_internship_ownership(posting_id, employer_id):
    rows = fetch_all(
        """
        SELECT posting_id
        FROM internships
        WHERE posting_id = %s AND employer_id = %s
        """,
        (posting_id, employer_id),
    )

    return len(rows) > 0
