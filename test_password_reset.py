
from pathlib import Path
import tomllib
from getpass import getpass
from supabase import create_client

secrets_path = Path(".streamlit/secrets.toml")

with secrets_path.open("rb") as file:
    secrets = tomllib.load(file)

supabase = create_client(
    secrets["SUPABASE_URL"],
    secrets["SUPABASE_KEY"]
)

email = input("Registered email: ")
otp = getpass("Enter password recovery OTP: ")
new_password = getpass("Enter your new password: ")

try:
    response = supabase.auth.verify_otp({
        "email": email,
        "token": otp,
        "type": "recovery"
    })

    if response.user:
        supabase.auth.update_user({
            "password": new_password
        })

        print("\nSUCCESS! Your password has been reset.")

except Exception as error:
    print("\nPASSWORD RESET FAILED.")
    print("Error:", error)
