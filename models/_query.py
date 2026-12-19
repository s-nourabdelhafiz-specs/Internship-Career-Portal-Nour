import logging
from datetime import date, datetime

from db import get_db_connection

log = logging.getLogger(__name__)


def _is_sqlite(conn):
    return conn.__class__.__module__.startswith("sqlite3")


def fetch_all(sql, params=()):
    conn = get_db_connection()
    cur = None
    try:
        if _is_sqlite(conn):
            import sqlite3
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(sql.replace("%s", "?"), params)
            return [dict(r) for r in cur.fetchall()]
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall()
    except Exception:
        log.exception("Database error (SELECT)")
        raise
    finally:
        _close(cur, conn)


def execute(sql, params=()):
    """INSERT/UPDATE/DELETE. Commits on success, rolls back on error. Returns rows changed."""
    conn = get_db_connection()
    cur = None
    try:
        cur = conn.cursor()
        cur.execute(sql.replace("%s", "?") if _is_sqlite(conn) else sql, params)
        conn.commit()
        return cur.rowcount
    except Exception:
        log.exception("Database error (write) - rolling back")
        try:
            conn.rollback()
        except Exception:
            log.warning("Rollback failed", exc_info=True)
        raise
    finally:
        _close(cur, conn)


def _close(cur, conn):
    if cur is not None:
        try:
            cur.close()
        except Exception:
            log.warning("Could not close cursor", exc_info=True)
    conn.close()


def to_date(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
