
from datetime import date, datetime
import mysql.connector
from db import get_db_connection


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
        if not student_id:
            return False, "Student session is missing. Please log in again."

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT cv_link FROM students WHERE student_id = %s",
                (student_id,),
            )
            student = cursor.fetchone()
            if not student or not student.get("cv_link"):
                return False, "Please add your CV link to your profile before applying."

            cursor.execute(
                "SELECT deadline, status FROM internships WHERE posting_id = %s",
                (posting_id,),
            )
            internship = cursor.fetchone()
            if not internship or internship.get("status") != "Active":
                return False, "This internship is no longer active."

            deadline = internship.get("deadline")
            if not deadline:
                return False, "This internship does not have a valid deadline."

            if isinstance(deadline, datetime):
                deadline_date = deadline.date()
            elif isinstance(deadline, date):
                deadline_date = deadline
            else:
                deadline_date = date.fromisoformat(str(deadline)[:10])

            if deadline_date < date.today():
                return False, "The application deadline has passed."

            cursor.execute(
                "SELECT application_id FROM applications WHERE student_id = %s AND posting_id = %s",
                (student_id, posting_id),
            )
            if cursor.fetchone():
                return False, "You have already applied for this internship."

            return True, "Eligible"
        except Exception as exc:
            return False, f"Error checking eligibility: {exc}"
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def submit(student_id, posting_id, cover_letter):
        eligible, message = Application.check_eligibility(student_id, posting_id)
        if not eligible:
            return False, message

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO applications (student_id, posting_id, cover_letter, status) VALUES (%s, %s, %s, 'Pending')",
                (student_id, posting_id, cover_letter),
            )
            conn.commit()
            return True, "Application submitted successfully."
        except mysql.connector.IntegrityError:
            conn.rollback()
            return False, "You have already applied for this internship."
        except Exception as exc:
            conn.rollback()
            return False, f"Failed to submit application: {exc}"
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def withdraw(application_id, student_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            query = """
                UPDATE applications
                SET status = 'Withdrawn'
                WHERE application_id = %s
                  AND student_id = %s
                  AND status = 'Pending'
            """
            cursor.execute(query, (application_id, student_id))

            if cursor.rowcount > 0:
                conn.commit()
                return True, "Application withdrawn successfully."

            conn.rollback()
            return False, "Application could not be withdrawn."

        except Exception as exc:
            conn.rollback()
            return False, f"Failed to withdraw application: {exc}"
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_applicants_by_posting(posting_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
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
            return [Application(**row) for row in rows]
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update_status(application_id, new_status, posting_id, employer_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            query = """
                UPDATE applications a
                JOIN internships i ON a.posting_id = i.posting_id
                SET a.status = %s
                WHERE a.application_id = %s
                  AND a.posting_id = %s
                  AND i.employer_id = %s
            """
            cursor.execute(query, (new_status, application_id, posting_id, employer_id))
            updated = cursor.rowcount > 0
            conn.commit()
            return updated
        except Exception:
            conn.rollback()
            return False
        finally:
            cursor.close()
            conn.close()


def get_student_applications(student_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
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
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()
