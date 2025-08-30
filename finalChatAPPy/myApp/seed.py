import os
import psycopg2
from werkzeug.security import generate_password_hash
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT", "5432")
    )

def insert_test_users():
    users = [
        ("alice", "alice@example.com", "password123"),
        ("bob", "bob@example.com", "secure456"),
        ("charlie", "charlie@example.com", "mypassword")
    ]

    with get_db_connection() as conn:
        cur = conn.cursor()
        for username, email, plain_password in users:
            hashed_password = generate_password_hash(plain_password)
            try:
                cur.execute(
                    "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                    (username, email, hashed_password)
                )
            except psycopg2.errors.UniqueViolation:
                conn.rollback()
                print(f"User {username} already exists, skipping.")
            else:
                conn.commit()
                print(f"User {username} inserted.")

if __name__ == "__main__":
    insert_test_users()
