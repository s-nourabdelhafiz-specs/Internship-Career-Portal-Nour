from db import get_db_connection

def create_interview(application_id, interview_date, location):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO interviews (applicationID, interviewDate, location) VALUES (%s, %s, %s)",
        (application_id, interview_date, location)
    )
    conn.commit()
    conn.close()