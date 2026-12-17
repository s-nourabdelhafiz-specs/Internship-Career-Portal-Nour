from db import get_db_connection

def create_notification(user_id, message):
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO Notifications (userID, message) VALUES (?, ?)',
        (user_id, message)
    )
    conn.commit()
    conn.close()

def get_user_notifications(user_id):
    conn = get_db_connection()
    notes = conn.execute(
        'SELECT * FROM Notifications WHERE userID = ?',
        (user_id,)
    ).fetchall()
    conn.close()
    return notes