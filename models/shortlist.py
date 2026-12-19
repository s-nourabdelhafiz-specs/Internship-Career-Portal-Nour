"""Shortlist Candidates - an employer marks applicants as Shortlisted / back to Pending.

applications(application_id, posting_id, student_id, cover_letter, status, applied_at)
internships(posting_id, employer_id, title, ...)   employers(employer_id, user_id, ...)
students(student_id, user_id, full_name, university, major, skills, cv_link)

Ownership (UC-17): every query is limited to the postings of the logged-in employer.
"""
from models._query import execute, fetch_all, to_date
from models.skill import parse_skills

# Withdrawn applications are not part of the employer's review list (UC-10).
VISIBLE_STATUSES = ("Pending", "Shortlisted", "Accepted", "Rejected")
FILTER_STATUSES = ("Pending", "Shortlisted")

_OWNER_SQL = (
    "SELECT a.status FROM applications a "
    "JOIN internships i ON i.posting_id = a.posting_id "
    "JOIN employers e ON e.employer_id = i.employer_id "
    "WHERE a.application_id = %s AND e.user_id = %s"
)


class Shortlist:
    @staticmethod
    def list_postings(employer_user_id):
        """The employer's own postings, for the filter drop-down."""
        return fetch_all(
            "SELECT i.posting_id, i.title FROM internships i "
            "JOIN employers e ON e.employer_id = i.employer_id "
            "WHERE e.user_id = %s ORDER BY i.title", [employer_user_id])

    @staticmethod
    def list_candidates(employer_user_id, posting_id=None, status=None):
        placeholders = ", ".join(["%s"] * len(VISIBLE_STATUSES))
        sql = (
            "SELECT a.application_id, a.status, a.applied_at, a.cover_letter, "
            "s.full_name, s.university, s.major, s.skills, s.cv_link, "
            "i.posting_id, i.title "
            "FROM applications a "
            "JOIN internships i ON i.posting_id = a.posting_id "
            "JOIN employers e ON e.employer_id = i.employer_id "
            "JOIN students s ON s.student_id = a.student_id "
            f"WHERE e.user_id = %s AND a.status IN ({placeholders})"
        )
        params = [employer_user_id, *VISIBLE_STATUSES]
        if posting_id:
            sql += " AND i.posting_id = %s"
            params.append(posting_id)
        if status in FILTER_STATUSES:
            sql += " AND a.status = %s"
            params.append(status)
        sql += " ORDER BY (a.status = 'Shortlisted') DESC, a.applied_at DESC"

        rows = fetch_all(sql, params)
        for row in rows:
            row["skill_list"] = parse_skills(row["skills"])
            row["applied_on"] = to_date(row["applied_at"])
        return rows

    @staticmethod
    def shortlist(application_id, employer_user_id):
        return Shortlist._transition(application_id, employer_user_id, "Pending", "Shortlisted")

    @staticmethod
    def unshortlist(application_id, employer_user_id):
        return Shortlist._transition(application_id, employer_user_id, "Shortlisted", "Pending")

    @staticmethod
    def _transition(application_id, employer_user_id, from_status, to_status):
        """Returns: ok | not_found (not yours / missing) | already | withdrawn | invalid | changed."""
        rows = fetch_all(_OWNER_SQL, [application_id, employer_user_id])
        if not rows:
            return "not_found"
        current = str(rows[0]["status"])
        if current == to_status:
            return "already"
        if current == "Withdrawn":
            return "withdrawn"
        if current != from_status:
            return "invalid"
        # The extra "AND status = from" protects against the student withdrawing at the same moment.
        changed = execute(
            "UPDATE applications SET status = %s WHERE application_id = %s AND status = %s",
            [to_status, application_id, from_status])
        return "ok" if changed else "changed"
