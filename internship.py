from db import get_db_connection

# A posting is visible to students only when it is Active AND not expired (UC-02).
_OPEN_CONDITION = "i.status = 'Active' AND i.deadline >= CURDATE()"

_LIST_COLUMNS = """
    i.postingID, i.title, i.location, i.workType, i.industry,
    i.duration, i.stipend, i.deadline,
    e.companyName, e.logoURL
"""


def _escape_like(text):
    """Make user text safe for LIKE (so '%' and '_' are searched literally)."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class Internship:
    # ---------- FR-05 / FR-06 / FR-07 ----------
    @staticmethod
    def find_active(keyword=None, location=None, work_type=None,
                    industry=None, duration=None):
        """Return active internships. With no arguments it is plain browsing
        (FR-05); `keyword` adds search (FR-06); the rest are filters (FR-07)."""
        sql = (
            f"SELECT {_LIST_COLUMNS} "
            "FROM Internships i JOIN Employers e ON e.employerID = i.employerID "
            f"WHERE {_OPEN_CONDITION}"
        )
        params = []

        if keyword:
            like = f"%{_escape_like(keyword.strip())}%"
            sql += (" AND (i.title LIKE %s OR e.companyName LIKE %s"
                    " OR i.description LIKE %s)")
            params += [like, like, like]
        if location:
            sql += " AND i.location = %s"
            params.append(location)
        if work_type:
            sql += " AND i.workType = %s"
            params.append(work_type)
        if industry:
            sql += " AND i.industry = %s"
            params.append(industry)
        if duration:
            sql += " AND i.duration = %s"
            params.append(duration)

        sql += " ORDER BY i.deadline ASC, i.postingID DESC"
        return Internship._fetch_all(sql, params)

    @staticmethod
    def get_filter_options():
        """Distinct values used to fill the filter drop-downs."""
        options = {}
        for key, column in (("locations", "location"),
                            ("work_types", "workType"),
                            ("industries", "industry"),
                            ("durations", "duration")):
            rows = Internship._fetch_all(
                f"SELECT DISTINCT i.{column} AS value FROM Internships i "
                f"WHERE {_OPEN_CONDITION} AND i.{column} IS NOT NULL "
                f"AND i.{column} <> '' ORDER BY i.{column}", [])
            options[key] = [r["value"] for r in rows]
        return options

    # ---------- FR-08 ----------
    @staticmethod
    def get_by_id(posting_id):
        """Full details of one posting, or None if it does not exist.
        `isOpen` tells the controller whether it can still be shown (UC-05 2a)."""
        sql = (
            "SELECT i.postingID, i.title, i.description, i.requirements, "
            "i.location, i.workType, i.industry, i.duration, i.stipend, "
            "i.deadline, i.status, "
            f"({_OPEN_CONDITION}) AS isOpen, "
            "e.companyName, e.logoURL, e.websiteURL, "
            "e.description AS companyDescription, u.email AS contactEmail "
            "FROM Internships i "
            "JOIN Employers e ON e.employerID = i.employerID "
            "JOIN Users u ON u.userID = e.userID "
            "WHERE i.postingID = %s"
        )
        rows = Internship._fetch_all(sql, [posting_id])
        return rows[0] if rows else None

   
    @staticmethod
    def _fetch_all(sql, params):
        conn = get_db_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            conn.close()

            def update_internship_status(posting_id, status):
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("UPDATE internships SET status = %s WHERE postingID = %s", (status, posting_id))
                conn.commit()
                conn.close()