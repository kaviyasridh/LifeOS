
import sqlite3
import tomllib
from pathlib import Path
from getpass import getpass

from supabase import create_client


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "lifeos.db"
SECRETS_PATH = BASE_DIR / ".streamlit" / "secrets.toml"

TABLES = [
    "tasks",
    "habits",
    "habit_logs",
    "goals",
    "events",
    "fitness",
    "meals",
    "journal"
]


# --------------------------------------------------
# 2. CONNECT TO SUPABASE
# --------------------------------------------------

def get_authenticated_user():

    with SECRETS_PATH.open("rb") as file:
        secrets = tomllib.load(file)

    supabase = create_client(
        secrets["SUPABASE_URL"],
        secrets["SUPABASE_KEY"]
    )

    print("\n===== LIFE OS DATABASE MIGRATION =====")

    email = input("Enter your registered email: ").strip()
    password = getpass("Enter your password: ")

    response = supabase.auth.sign_in_with_password({
        "email": email,
        "password": password
    })

    if not response.user:
        raise Exception("Supabase login failed.")

    print("\nSupabase login successful!")

    return response.user.id


# --------------------------------------------------
# 3. MIGRATE SQLITE DATABASE
# --------------------------------------------------

def migrate_database(user_id):

    if not DB_PATH.exists():
        raise FileNotFoundError("lifeos.db was not found.")

    conn = sqlite3.connect(DB_PATH)

    try:
        conn.execute("PRAGMA foreign_keys = ON")

        with conn:

            for table in TABLES:

                # Check existing columns
                columns = [
                    row[1]
                    for row in conn.execute(
                        f"PRAGMA table_info({table})"
                    ).fetchall()
                ]

                if "user_id" not in columns:

                    conn.execute(
                        f"ALTER TABLE {table} ADD COLUMN user_id TEXT"
                    )

                    print(f"Added user_id column to {table}")

                # Check for records owned by another account
                existing_users = conn.execute(
                    f"""
                    SELECT DISTINCT user_id
                    FROM {table}
                    WHERE user_id IS NOT NULL
                    AND user_id != ''
                    """
                ).fetchall()

                if any(row[0] != user_id for row in existing_users):
                    raise Exception(
                        f"Existing records in {table} belong to "
                        "another account. Migration stopped."
                    )

                # Assign existing records to your account
                conn.execute(
                    f"""
                    UPDATE {table}
                    SET user_id = ?
                    WHERE user_id IS NULL OR user_id = ''
                    """,
                    (user_id,)
                )

                # Create an index for faster user-specific queries
                conn.execute(
                    f"""
                    CREATE INDEX IF NOT EXISTS
                    idx_{table}_user_id
                    ON {table}(user_id)
                    """
                )

                count = conn.execute(
                    f"SELECT COUNT(*) FROM {table} WHERE user_id = ?",
                    (user_id,)
                ).fetchone()[0]

                print(f"{table}: {count} records assigned to your account")

        print("\n======================================")
        print("DATABASE MIGRATION COMPLETED!")
        print("All existing records are preserved.")
        print("Your account ID has been assigned to your records.")
        print("======================================")

    finally:
        conn.close()


# --------------------------------------------------
# 4. RUN MIGRATION
# --------------------------------------------------

if __name__ == "__main__":

    try:
        authenticated_user_id = get_authenticated_user()

        migrate_database(authenticated_user_id)

    except Exception as error:
        print("\nMIGRATION FAILED.")
        print("Error:", error)

