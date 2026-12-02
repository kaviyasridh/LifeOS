
import sqlite3
from pathlib import Path

# Locate the Life OS database
DB_PATH = Path(__file__).resolve().parent / "lifeos.db"

print("Checking Life OS database...")
print("Database location:", DB_PATH)

if not DB_PATH.exists():
    print("ERROR: lifeos.db was not found!")
else:
    try:
        conn = sqlite3.connect(DB_PATH)

        # 1. Check database integrity
        result = conn.execute("PRAGMA integrity_check").fetchone()
        print("\n1. Database integrity:", result[0])

        # 2. List existing tables
        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
        """).fetchall()

        print("\n2. Existing database tables:")
        if tables:
            for table in tables:
                print("-", table[0])
        else:
            print("No tables found yet.")

        # 3. Test write access safely, then roll back
        conn.execute("BEGIN")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS _lifeos_connection_test (
                id INTEGER PRIMARY KEY,
                message TEXT
            )
        """)
        conn.execute(
            "INSERT INTO _lifeos_connection_test (message) VALUES (?)",
            ("Connection test",)
        )
        conn.rollback()

        print("\n3. Write test: PASSED")
        print("Test transaction rolled back; no test data was saved.")

        conn.close()
        print("\nSUCCESS: Life OS can connect to its database!")

    except sqlite3.Error as error:
        print("\nDATABASE ERROR:", error)
