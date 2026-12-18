from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from models._query import execute, fetch_all, to_date

WORK_TYPES = ("On-site", "Hybrid", "Remote")
_MAX_STIPEND = Decimal("99999999.99")

# employer_id of the logged-in user, evaluated inside the statement
_MY_EMPLOYER = "(SELECT employer_id FROM employers WHERE user_id = %s)"


def validate_posting(form, today=None):
    """Returns (clean_data, errors) for the edit form (UC-14 ext. 5a)."""
    today = today or date.today()
    data = {k: (form.get(k) or "").strip() for k in (
        "title", "description", "requirements", "location", "work_type",
        "industry", "duration", "stipend", "deadline")}
    errors = {}

    required = {"title": ("Title", 200), "description": ("Description", 5000),
                "location": ("Location", 100)}
    for key, (label, limit) in required.items():
        if not data[key]:
            errors[key] = f"{label} is required."
        elif len(data[key]) > limit:
            errors[key] = f"{label} must be {limit} characters or fewer."
    for key, label, limit in (("requirements", "Requirements", 3000),
                              ("industry", "Industry", 100), ("duration", "Duration", 50)):
        if len(data[key]) > limit:
            errors[key] = f"{label} must be {limit} characters or fewer."

    if data["work_type"] not in WORK_TYPES:
        errors["work_type"] = "Choose On-site, Hybrid or Remote."

    stipend = None
    if data["stipend"]:
        try:
            stipend = Decimal(data["stipend"])
            if not stipend.is_finite() or stipend < 0 or stipend > _MAX_STIPEND:
                raise InvalidOperation
        except InvalidOperation:
            errors["stipend"] = "Stipend must be a positive number."
            stipend = None
    data["stipend_value"] = None if stipend is None else format(stipend, ".2f")

    if not data["deadline"]:
        errors["deadline"] = "Deadline is required."
    else:
        try:
            deadline = datetime.strptime(data["deadline"], "%Y-%m-%d").date()
            if deadline < today:
                errors["deadline"] = "The deadline can't be in the past."
        except ValueError:
            errors["deadline"] = "Enter a valid date."
    return data, errors


class Posting:
    @staticmethod
    def list_for_employer(user_id):
        rows = fetch_all(
            "SELECT i.posting_id, i.title, i.location, i.work_type, i.deadline, i.status, "
            "(SELECT COUNT(*) FROM applications a "
            " WHERE a.posting_id = i.posting_id AND a.status <> 'Withdrawn') AS applicant_count "
            "FROM internships i JOIN employers e ON e.employer_id = i.employer_id "
            "WHERE e.user_id = %s ORDER BY i.posting_id DESC", [user_id])
        for row in rows:
            row["deadline"] = to_date(row["deadline"])
        return rows

    @staticmethod
    def get_owned(posting_id, user_id):
        """UC-17 Verify Ownership. Returns ("ok", row) | ("not_found", None) | ("forbidden", None)."""
        rows = fetch_all(
            "SELECT i.posting_id, i.title, i.description, i.requirements, i.location, "
            "i.work_type, i.industry, i.duration, i.stipend, i.deadline, i.status, "
            "e.user_id AS owner_user_id "
            "FROM internships i JOIN employers e ON e.employer_id = i.employer_id "
            "WHERE i.posting_id = %s", [posting_id])
        if not rows:
            return "not_found", None
        row = rows[0]
        if str(row.pop("owner_user_id")) != str(user_id):
            return "forbidden", None
        row["deadline"] = to_date(row["deadline"])
        return "ok", row

    @staticmethod
    def application_count(posting_id):
        rows = fetch_all("SELECT COUNT(*) AS n FROM applications WHERE posting_id = %s", [posting_id])
        return int(rows[0]["n"])

    @staticmethod
    def update(posting_id, user_id, data):
        """Only Active postings of this employer can be edited."""
        execute(
            "UPDATE internships SET title = %s, description = %s, requirements = %s, location = %s, "
            "work_type = %s, industry = %s, duration = %s, stipend = %s, deadline = %s "
            f"WHERE posting_id = %s AND employer_id = {_MY_EMPLOYER} AND LOWER(status) = 'active'",
            [data["title"], data["description"], data["requirements"] or None, data["location"],
             data["work_type"], data["industry"] or None, data["duration"] or None,
             data["stipend_value"], data["deadline"], posting_id, user_id])

    @staticmethod
    def close(posting_id, user_id):
        """Active -> Closed (hidden from students). Returns True if a row changed."""
        changed = execute(
            f"UPDATE internships SET status = 'Closed' WHERE posting_id = %s "
            f"AND employer_id = {_MY_EMPLOYER} AND LOWER(status) = 'active'",
            [posting_id, user_id])
        return bool(changed)

    @staticmethod
    def delete(posting_id, user_id):

        state, row = Posting.get_owned(posting_id, user_id)
        if state != "ok":
            return state
        status = str(row["status"]).lower()
        if status not in ("active", "closed"):
            return "blocked" 
        deleted = execute(
            f"DELETE FROM internships WHERE posting_id = %s AND employer_id = {_MY_EMPLOYER} "
            "AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.posting_id = internships.posting_id)",
            [posting_id, user_id])
        if deleted:
            return "deleted"
        if status == "active":
            Posting.close(posting_id, user_id)
            return "closed_instead"
        return "kept_closed"
