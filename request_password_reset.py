
from pathlib import Path
import tomllib
from supabase import create_client

secrets_path = Path(".streamlit/secrets.toml")

with secrets_path.open("rb") as file:
    secrets = tomllib.load(file)

supabase = create_client(
    secrets["SUPABASE_URL"],
    secrets["SUPABASE_KEY"]
)

email = input("Enter your registered email: ")

try:
    supabase.auth.reset_password_for_email(email)

    print("\nPassword recovery request submitted!")
    print("Check your inbox for a NEW recovery email.")

except Exception as error:
    print("\nRequest failed.")
    print("Error:", error)
