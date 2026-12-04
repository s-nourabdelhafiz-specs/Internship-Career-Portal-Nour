"""Unit tests for query building - uses a fake DB layer, no MySQL needed."""
from unittest.mock import patch

from models.internship import Internship, _escape_like


def _capture(sql_params):
    def fake(sql, params):
        sql_params.append((sql, params))
        return []
    return fake


def test_browse_only_active_and_not_expired():
    calls = []
    with patch.object(Internship, "_fetch_all", side_effect=_capture(calls)):
        Internship.find_active()
    sql, params = calls[0]
    assert "status = 'Active'" in sql and "deadline >= CURDATE()" in sql
    assert params == []


def test_search_matches_title_and_company():
    calls = []
    with patch.object(Internship, "_fetch_all", side_effect=_capture(calls)):
        Internship.find_active(keyword="abc")
    sql, params = calls[0]
    assert "i.title LIKE" in sql and "e.companyName LIKE" in sql
    assert params == ["%abc%"] * 3


def test_filters_are_parameterized():
    calls = []
    with patch.object(Internship, "_fetch_all", side_effect=_capture(calls)):
        Internship.find_active(location="Cairo", work_type="Remote", industry="Design")
    sql, params = calls[0]
    assert params == ["Cairo", "Remote", "Design"]
    assert "Cairo" not in sql


def test_sql_injection_string_stays_in_params():
    evil = "'; DROP TABLE Internships; --"
    calls = []
    with patch.object(Internship, "_fetch_all", side_effect=_capture(calls)):
        Internship.find_active(keyword=evil)
    sql, params = calls[0]
    assert "DROP TABLE" not in sql
    assert evil in params[0]


def test_like_wildcards_escaped():
    assert _escape_like("50%_off") == "50\\%\\_off"


def test_get_by_id_returns_none_when_missing():
    with patch.object(Internship, "_fetch_all", return_value=[]):
        assert Internship.get_by_id(999) is None