
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).parent
SOURCE_DB = BASE_DIR / "lifeos.db"

USER_A = "1ed24f47-e8bc-4b2a-aa22-25837314ed85"
USER_B = "f2217d96-6b19-4869-b638-1b620e0d0ee5"

USER_DATA_DIR = BASE_DIR / "user_data"
DEST_DB = USER_DATA_DIR / f"user_{USER_A}.db"
USER_B_DB = USER_DATA_DIR / f"user_{USER_B}.db"

# Safety checks
if not SOURCE_DB.exists():
    raise FileNotFoundError("Legacy lifeos.db not found.")

if not USER_B_DB.exists():
    raise FileNotFoundError("User B database not found. Stopping.")

if DEST_DB.exists():
    raise FileExistsError(
        f"User A database already exists: {DEST_DB}\n"
        "Migration stopped to prevent duplicate data."
    )

USER_DATA_DIR.mkdir(exist_ok=True)

schemas = {
    "tasks": """
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            category TEXT,
            priority TEXT,
            due_date TEXT,
            status TEXT
        )
    """,
    "habits": """
        CREATE TABLE habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            created_at TEXT
        )
    """,
    "habit_logs": """
        CREATE TABLE habit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER,
            log_date TEXT
        )
    """,
    "goals": """
        CREATE TABLE goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            target TEXT,
            deadline TEXT,
            progress INTEGER
        )
    """,
    "events": """
        CREATE TABLE events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            event_date TEXT,
            event_time TEXT,
            description TEXT
        )
    """,
    "fitness": """
        CREATE TABLE fitness (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            activity TEXT,
            duration INTEGER,
            calories INTEGER,
            log_date TEXT
        )
    """,
    "meals": """
        CREATE TABLE meals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meal_name TEXT,
            calories INTEGER,
            protein REAL,
            log_date TEXT
        )
    """,
    "journal": """
        CREATE TABLE journal (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_date TEXT,
            mood TEXT,
            content TEXT
        )
    """
}

# Explicitly define source columns and ownership conditions.
columns = {
    "tasks": "id, title, category, priority, due_date, status",
    "habits": "id, name, created_at",
    "habit_logs": "id, habit_id, log_date",
    "goals": "id, title, target, deadline, progress",
    "events": "id, title, event_date, event_time, description",
    "fitness": "id, activity, duration, calories, log_date",
    "meals": "id, meal_name, calories, protein, log_date",
    "journal": "id, entry_date, mood, content"
}

source = sqlite3.connect(
    f"{SOURCE_DB.resolve().as_uri()}?mode=ro",
    uri=True
)

destination = None

try:
    destination = sqlite3.connect(DEST_DB)
    source.row_factory = sqlite3.Row

    destination.execute("PRAGMA foreign_keys = ON")
    destination.execute("BEGIN")

    # Create User A's independent tables.
    for table, schema in schemas.items():
        destination.execute(schema)

    total_records = 0

    for table, selected_columns in columns.items():

        if table == "tasks":
            condition = "user_id = ? OR user_id IS NULL"
            params = (USER_A,)
        else:
            condition = "user_id = ?"
            params = (USER_A,)

        query = f"""
            SELECT {selected_columns}
            FROM "{table}"
            WHERE {condition}
        """

        records = source.execute(query, params).fetchall()

        if records:
            placeholders = ", ".join(
                ["?"] * len(selected_columns.split(","))
            )

            insert_query = f"""
                INSERT INTO "{table}" ({selected_columns})
                VALUES ({placeholders})
            """

            destination.executemany(
                insert_query,
                [tuple(record) for record in records]
            )

        count = len(records)
        total_records += count

        print(f"{table}: {count} records copied")

    destination.commit()

    print("\nMIGRATION COMPLETED!")
    print(f"Total records copied: {total_records}")
    print(f"User A database: {DEST_DB}")

except Exception:
    if destination:
        destination.rollback()
    raise

finally:
    source.close()
    if destination:
        destination.close()
