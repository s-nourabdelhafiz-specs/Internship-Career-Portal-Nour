from db import fetch_one, get_db_connection


class Notification:
    @staticmethod
    def create(user_id, message):
        conn = get_db_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO notifications (user_id, message, is_read) VALUES (%s, %s, 0)",
                (user_id, message),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @staticmethod
    def get_by_user(user_id):
        conn = get_db_connection()
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT notification_id, user_id, message, is_read, created_at
                FROM notifications
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (user_id,),
            )
            return cursor.fetchall()
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @staticmethod
    def mark_as_read(notification_id, user_id):
        conn = get_db_connection()
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE notifications
                SET is_read = 1
                WHERE notification_id = %s AND user_id = %s
                """,
                (notification_id, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @staticmethod
    def create_for_application(application_id, new_status):
        row = fetch_one(
            """
            SELECT s.user_id, i.title
            FROM applications a
            JOIN students s ON s.student_id = a.student_id
            JOIN internships i ON i.posting_id = a.posting_id
            WHERE a.application_id = %s
            """,
            (application_id,),
        )
        if not row:
            return None
        message = f"Your application for {row['title']} is now {new_status}."
        return Notification.create(row["user_id"], message)
