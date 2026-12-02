
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).parent

database_files = [BASE_DIR / "lifeos.db"]
user_data_dir = BASE_DIR / "user_data"

if user_data_dir.exists():
    database_files.extend(user_data_dir.glob("*.db"))

for db_path in database_files:
    if not db_path.exists():
        continue

    print("\n" + "=" * 55)
    print("DATABASE:", db_path.name)
    print("=" * 55)

    connection = sqlite3.connect(
        f"{db_path.resolve().as_uri()}?mode=ro",
        uri=True
    )

    cursor = connection.cursor()

    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table'
        AND name NOT LIKE 'sqlite_%'
    """)

    for (table,) in cursor.fetchall():
        cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
        count = cursor.fetchone()[0]
        print(f"{table}: {count} records")

    connection.close()

print("\nDATABASE VERIFICATION COMPLETED!")
