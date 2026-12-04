from datetime import date
import mysql.connector
from mysql.connector import Error

class DatabaseConnection:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseConnection, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, "connection") or self.connection is None:
            try:
                self.connection = mysql.connector.connect(
                    host="localhost",
                    user="root",
                    password="",
                    database="internship_portal"
                )
            except Error as e:
                print("Error connecting to MySQL:", e)
                self.connection = None

    def get_connection(self):
        return self.connection


class Internship:
    def __init__(self, postingID, employerID, title, description, qualifications, location, workType, duration, stipend, deadline, status, createdAt=None, industry=None):
        self.postingID = postingID
        self.employerID = employerID
        self.title = title
        self.description = description
        self.qualifications = qualifications
        self.location = location
        self.workType = workType
        self.duration = duration
        self.stipend = stipend
        self.deadline = deadline
        self.status = status
        self.createdAt = createdAt
        self.industry = industry

    @staticmethod
    def create(employer_id, title, description, qualifications, location, work_type, duration, stipend, deadline, industry):
        if str(deadline) < str(date.today()):
            return False, "Deadline must be in the future."
        db = DatabaseConnection().get_connection()
        cursor = db.cursor()
        query = """
            INSERT INTO Internships (employerID, title, description, qualifications, location, workType, duration, stipend, deadline, status, industry)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Active', %s)
        """
        cursor.execute(query, (employer_id, title, description, qualifications, location, work_type, duration, stipend, deadline, industry))
        db.commit()
        return True, "Internship posted successfully."

    @staticmethod
    def get_by_employer(employer_id):
        db = DatabaseConnection().get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Internships WHERE employerID = %s ORDER BY createdAt DESC", (employer_id,))
        rows = cursor.fetchall()
        return [Internship(**row) for row in rows]

    @staticmethod
    def verify_ownership(posting_id, employer_id):
        db = DatabaseConnection().get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT postingID FROM Internships WHERE postingID = %s AND employerID = %s", (posting_id, employer_id))
        return cursor.fetchone() is not None