
from pathlib import Path
import tomllib
from getpass import getpass

from supabase import create_client

# Load Supabase credentials
secrets_path = Path(".streamlit/secrets.toml")

with secrets_path.open("rb") as file:
    secrets = tomllib.load(file)

SUPABASE_URL = secrets["SUPABASE_URL"]
SUPABASE_KEY = secrets["SUPABASE_KEY"]

# Connect to Supabase
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("\n===== LIFE OS SUPABASE LOGIN TEST =====")

email = input("Enter your registered email: ")
password = input("Enter your Life OS password: ")

try:
    response = supabase.auth.sign_in_with_password({
        "email": email,
        "password": password
    })

    if response.user:
        print("\nSUCCESS! Supabase login is working.")
        print("Logged-in email:", response.user.email)
        print("User ID:", response.user.id)
        print("\nYour Life OS cloud authentication is ready!")

except Exception as error:
    print("\nLOGIN FAILED.")
    print("Error:", error)
