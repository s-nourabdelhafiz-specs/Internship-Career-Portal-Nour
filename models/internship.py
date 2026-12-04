from datetime import date
from db import get_connection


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
        if str(deadline) < str(date.today()):
            return False, "Deadline must be in the future."
        db = get_connection()
        cursor = db.cursor()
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
        db.commit()
        cursor.close()
        db.close()
        return True, "Internship posted successfully."

    @staticmethod
    def get_by_employer(employer_id):
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM internships WHERE employer_id = %s ORDER BY created_at DESC",
            (employer_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
        db.close()
        return [Internship(**row) for row in rows]

    @staticmethod
    def verify_ownership(posting_id, employer_id):
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT posting_id FROM internships WHERE posting_id = %s AND employer_id = %s",
            (posting_id, employer_id),
        )
        result = cursor.fetchone() is not None
        cursor.close()
        db.close()
        return result