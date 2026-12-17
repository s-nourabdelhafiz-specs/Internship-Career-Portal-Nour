from unittest.mock import MagicMock, patch
from models.internship import save_internship
from models.notification import Notification


def _mock_conn(side_effect=None, fetchall_result=None, rowcount=1):
    conn = MagicMock()
    cursor = MagicMock()
    if side_effect is not None:
        cursor.execute.side_effect = side_effect
    if fetchall_result is not None:
        cursor.fetchall.return_value = fetchall_result
    cursor.rowcount = rowcount
    cursor.lastrowid = 1
    conn.cursor.return_value = cursor
    return conn, cursor


def test_ut13_save_posting_adds_one_row():
    conn, cursor = _mock_conn()
    with patch("models.internship.get_db_connection", return_value=conn):
        ok, msg = save_internship(student_id=10, posting_id=5)
    assert ok is True
    assert "saved" in msg.lower()
    cursor.execute.assert_called_once()
    conn.commit.assert_called_once()


def test_ut14_save_same_posting_again_rejected():
    conn, _ = _mock_conn(side_effect=Exception("Duplicate entry for key 'uq_student_posting'"))
    with patch("models.internship.get_db_connection", return_value=conn):
        ok, msg = save_internship(student_id=10, posting_id=5)
    assert ok is False
    assert "already saved" in msg.lower()
    conn.rollback.assert_called_once()


def test_ut15_employer_status_change_creates_notification():
    conn, cursor = _mock_conn()
    with patch("models.notification.get_db_connection", return_value=conn):
        nid = Notification.create(user_id=7, message="Your application was Shortlisted.")
    assert nid == 1
    cursor.execute.assert_called_once()
    conn.commit.assert_called_once()


def test_ut16_student_opens_only_own_notifications():
    expected = [{"notification_id": 1, "user_id": 7, "message": "Accepted", "is_read": 0}]
    conn, cursor = _mock_conn(fetchall_result=expected)
    with patch("models.notification.get_db_connection", return_value=conn):
        rows = Notification.get_by_user(user_id=7)
    assert rows == expected
    args = cursor.execute.call_args[0]
    assert args[1] == (7,)