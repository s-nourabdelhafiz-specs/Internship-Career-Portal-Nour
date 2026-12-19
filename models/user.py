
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

    cursor.close()
    conn.close()

    return users


def delete_user_by_id(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM users WHERE user_id = %s",
        (user_id,)
    )

    conn.commit()

    cursor.close()
    conn.close()


def create_password_reset_token(user_id, token_hash):
    connection = get_db_connection()
    cursor = connection.cursor()

    query = """
    INSERT INTO password_reset_tokens (user_id, token_hash, expires_at)
    VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL 15 MINUTE))
    """

    cursor.execute(query, (user_id, token_hash))
    connection.commit()

    cursor.close()
    connection.close()


def get_valid_reset_token(token_hash):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
    SELECT * FROM password_reset_tokens
    WHERE token_hash = %s
    AND expires_at > NOW()
    AND used_at IS NULL
    """

    cursor.execute(query, (token_hash,))
    token = cursor.fetchone()

    cursor.close()
    connection.close()

    return token


def update_user_password(user_id, password_hash):
    connection = get_db_connection()
    cursor = connection.cursor()

    query = """
    UPDATE users
    SET password_hash = %s
    WHERE user_id = %s
    """

    cursor.execute(query, (password_hash, user_id))
    connection.commit()

    cursor.close()
    connection.close()


def mark_reset_token_as_used(token_hash):
    connection = get_db_connection()
    cursor = connection.cursor()

    query = """
    UPDATE password_reset_tokens
    SET used_at = NOW()
    WHERE token_hash = %s
    AND used_at IS NULL
    """

    cursor.execute(query, (token_hash,))
    connection.commit()

    cursor.close()
    connection.close()
