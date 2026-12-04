from datetime import date
from models.internship import DatabaseConnection

class Application:
    def __init__(self, applicationID, studentID, postingID, coverLetter, status, appliedAt=None, fullName=None, university=None, major=None, graduationYear=None, skills=None, cvLink=None):
        self.applicationID = applicationID
        self.studentID = studentID
        self.postingID = postingID
        self.coverLetter = coverLetter
        self.status = status
        self.appliedAt = appliedAt
        self.fullName = fullName
        self.university = university
        self.major = major
        self.graduationYear = graduationYear
        self.skills = skills
        self.cvLink = cvLink

    @staticmethod
    def check_eligibility(student_id, posting_id):
        db = DatabaseConnection().get_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT cvLink FROM Students WHERE studentID = %s", (student_id,))
        student = cursor.fetchone()
        if not student or not student["cvLink"]:
            return False, "Please add your CV link to your profile before applying."

        cursor.execute("SELECT deadline, status FROM Internships WHERE postingID = %s", (posting_id,))
        internship = cursor.fetchone()
        if not internship or internship["status"] != "Active":
            return False, "This internship is no longer active."
        if str(internship["deadline"]) < str(date.today()):
            return False, "The application deadline has passed."

        cursor.execute("SELECT applicationID FROM Applications WHERE studentID = %s AND postingID = %s", (student_id, posting_id))
        if cursor.fetchone():
            return False, "You have already applied for this internship."

        return True, "Eligible"

    @staticmethod
    def submit(student_id, posting_id, cover_letter):
        eligible, message = Application.check_eligibility(student_id, posting_id)
        if not eligible:
            return False, message

        db = DatabaseConnection().get_connection()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO Applications (studentID, postingID, coverLetter, status) VALUES (%s, %s, %s, 'Pending')",
            (student_id, posting_id, cover_letter)
        )
        db.commit()
        return True, "Application submitted successfully."

    @staticmethod
    def get_applicants_by_posting(posting_id):
        db = DatabaseConnection().get_connection()
        cursor = db.cursor(dictionary=True)
        query = """
            SELECT a.applicationID, a.studentID, a.postingID, a.coverLetter, a.status, a.appliedAt,
                   s.fullName, s.university, s.major, s.graduationYear, s.skills, s.cvLink
            FROM Applications a
            JOIN Students s ON a.studentID = s.studentID
            WHERE a.postingID = %s
        """
        cursor.execute(query, (posting_id,))
        rows = cursor.fetchall()
        return [Application(**row) for row in rows]

    @staticmethod
    def update_status(application_id, new_status):
        db = DatabaseConnection().get_connection()
        cursor = db.cursor()
        cursor.execute("UPDATE Applications SET status = %s WHERE applicationID = %s", (new_status, application_id))
        db.commit()