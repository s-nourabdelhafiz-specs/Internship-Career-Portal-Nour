from db import get_db_connection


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