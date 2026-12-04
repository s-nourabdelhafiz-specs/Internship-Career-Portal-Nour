from datetime import date
from db import get_connection


class Application:
    def __init__(
        self,
        application_id,
        student_id,
        posting_id,
        cover_letter,
        status,
        applied_at=None,
        full_name=None,
        university=None,
        major=None,
        graduation_year=None,
        skills=None,
        cv_link=None,
    ):
        self.application_id = application_id
        self.student_id = student_id
        self.posting_id = posting_id
        self.cover_letter = cover_letter
        self.status = status
        self.applied_at = applied_at
        self.full_name = full_name
        self.university = university
        self.major = major
        self.graduation_year = graduation_year
        self.skills = skills
        self.cv_link = cv_link

    @staticmethod
    def check_eligibility(student_id, posting_id):
        db = get_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT cv_link FROM students WHERE student_id = %s", (student_id,))
        student = cursor.fetchone()
        if not student or not student["cv_link"]:
            cursor.close()
            db.close()
            return False, "Please add your CV link to your profile before applying."

        cursor.execute(
            "SELECT deadline, status FROM internships WHERE posting_id = %s",
            (posting_id,),
        )
        internship = cursor.fetchone()
        if not internship or internship["status"] != "Active":
            cursor.close()
            db.close()
            return False, "This internship is no longer active."
        if str(internship["deadline"]) < str(date.today()):
            cursor.close()
            db.close()
            return False, "The application deadline has passed."

        cursor.execute(
            "SELECT application_id FROM applications WHERE student_id = %s AND posting_id = %s",
            (student_id, posting_id),
        )
        if cursor.fetchone():
            cursor.close()
            db.close()
            return False, "You have already applied for this internship."

        cursor.close()
        db.close()
        return True, "Eligible"

    @staticmethod
    def submit(student_id, posting_id, cover_letter):
        eligible, message = Application.check_eligibility(student_id, posting_id)
        if not eligible:
            return False, message

        db = get_connection()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO applications (student_id, posting_id, cover_letter, status) VALUES (%s, %s, %s, 'Pending')",
            (student_id, posting_id, cover_letter),
        )
        db.commit()
        cursor.close()
        db.close()
        return True, "Application submitted successfully."

    @staticmethod
    def get_applicants_by_posting(posting_id):
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        query = """
            SELECT a.application_id, a.student_id, a.posting_id, a.cover_letter, a.status, a.applied_at,
                   s.full_name, s.university, s.major, s.graduation_year, s.skills, s.cv_link
            FROM applications a
            JOIN students s ON a.student_id = s.student_id
            WHERE a.posting_id = %s
            ORDER BY a.applied_at DESC
        """
        cursor.execute(query, (posting_id,))
        rows = cursor.fetchall()
        cursor.close()
        db.close()
        return [Application(**row) for row in rows]

    @staticmethod
    def update_status(application_id, new_status, employer_id):
        db = get_connection()
        cursor = db.cursor()
        query = """
            UPDATE applications a
            JOIN internships i ON a.posting_id = i.posting_id
            SET a.status = %s
            WHERE a.application_id = %s AND i.employer_id = %s
        """
        cursor.execute(query, (new_status, application_id, employer_id))
        updated = cursor.rowcount > 0
        db.commit()
        cursor.close()
        db.close()
        return updated


def get_student_applications(student_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
    SELECT
        applications.application_id,
        internships.title AS internship_title,
        employers.company_name,
        applications.applied_at,
        applications.status
    FROM applications
    JOIN internships
        ON applications.posting_id = internships.posting_id
    JOIN employers
        ON internships.employer_id = employers.employer_id
    WHERE applications.student_id = %s
    ORDER BY applications.applied_at DESC
    """

    cursor.execute(query, (student_id,))
    applications = cursor.fetchall()

    cursor.close()
    connection.close()

    return applications