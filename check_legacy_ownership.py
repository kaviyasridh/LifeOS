
import sqlite3
from pathlib import Path

PROJECT_DIR = Path(__file__).parent
LEGACY_DB = PROJECT_DIR / "lifeos.db"
USER_DATA_DIR = PROJECT_DIR / "user_data"

# Find user IDs from individual database filenames
user_ids = {
    path.stem.removeprefix("user_")
    for path in USER_DATA_DIR.glob("user_*.db")
} if USER_DATA_DIR.exists() else set()

if not LEGACY_DB.exists():
    print("lifeos.db not found.")
    raise SystemExit

connection = sqlite3.connect(
    f"file:{LEGACY_DB.resolve().as_posix()}?mode=ro",
    uri=True
)
cursor = connection.cursor()

cursor.execute("""
    SELECT name FROM sqlite_master
    WHERE type = 'table'
    AND name NOT LIKE 'sqlite_%'
""")

tables = [row[0] for row in cursor.fetchall()]

print("\nINDIVIDUAL DATABASE USER IDs:")
for user_id in sorted(user_ids):
    print(user_id)

print("\nLEGACY DATABASE OWNERSHIP REPORT")

for table in tables:
    cursor.execute(f'PRAGMA table_info("{table}")')
    columns = [row[1] for row in cursor.fetchall()]

    print(f"\nTABLE: {table}")

    if "user_id" not in columns:
        print("No user_id column — needs manual review.")
        continue

    cursor.execute(f"""
        SELECT user_id, COUNT(*)
        FROM "{table}"
        GROUP BY user_id
        ORDER BY user_id
    """)

    results = cursor.fetchall()

    if not results:
        print("No records.")
        continue

    for owner, count in results:
        if owner in user_ids:
            label = "MATCHES INDIVIDUAL DATABASE"
        elif owner is None:
            label = "NULL OWNER"
        else:
            label = "OTHER USER"

        print(f"{label}: {count} records")

connection.close()

print("\nOwnership inspection completed.")
