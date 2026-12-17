from db import get_db_connection

def create_user(email, password_hash, role):
    connection = get_db_connection()
    cursor = connection.cursor()

    query = """
    INSERT INTO users (email, password_hash, role)
    VALUES (%s, %s, %s)
    """

    cursor.execute(query, (email, password_hash, role))
    connection.commit()

    user_id = cursor.lastrowid

    cursor.close()
    connection.close()

    return user_id
def get_user_by_email(email):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = "SELECT * FROM users WHERE email = %s"
    cursor.execute(query, (email,))

    user = cursor.fetchone()

    cursor.close()
    connection.close()

    return user
def get_all_users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    conn.close()
    return users

def delete_user_by_id(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE userID = %s", (user_id,))
    conn.commit()
    conn.close()