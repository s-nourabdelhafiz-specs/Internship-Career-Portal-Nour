
from db import get_db_connection


def get_student_applications(student_id):
    connection = get_db_connection()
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
