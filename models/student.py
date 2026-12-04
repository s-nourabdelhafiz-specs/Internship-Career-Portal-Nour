
from db import get_db_connection


def create_student(user_id, full_name, university, major, graduation_year, skills, cv_link):
    connection = get_db_connection()
    cursor = connection.cursor()

    query = """
    INSERT INTO students
    (user_id, full_name, university, major, graduation_year, skills, cv_link)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    cursor.execute(query, (
        user_id,
        full_name,
        university,
        major,
        graduation_year,
        skills,
        cv_link
    ))

    connection.commit()

    cursor.close()
    connection.close()


def get_student_by_user_id(user_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
    SELECT *
    FROM students
    WHERE user_id = %s
    """

    cursor.execute(query, (user_id,))
    student = cursor.fetchone()

    cursor.close()
    connection.close()

    return student
def update_student(user_id, full_name, university, major, graduation_year, skills, cv_link):
    connection = get_db_connection()
    cursor = connection.cursor()

    query = """
    UPDATE students
    SET full_name = %s,
        university = %s,
        major = %s,
        graduation_year = %s,
        skills = %s,
        cv_link = %s
    WHERE user_id = %s
    """

    cursor.execute(query, (
        full_name,
        university,
        major,
        graduation_year,
        skills,
        cv_link,
        user_id
    ))

    connection.commit()

    cursor.close()
    connection.close()