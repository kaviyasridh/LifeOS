
import streamlit as st


# --------------------------------------------------
# SESSION MANAGEMENT
# --------------------------------------------------

def save_user_session(response):
    """Save the authenticated user's details in Streamlit."""

    if response.user and response.session:
        st.session_state["authenticated"] = True
        st.session_state["user"] = response.user
        st.session_state["access_token"] = response.session.access_token
        st.session_state["refresh_token"] = response.session.refresh_token
        return True

    return False


def clear_user_session():
    """Clear the user's authentication details."""

    for key in [
        "authenticated",
        "user",
        "access_token",
        "refresh_token"
    ]:
        st.session_state.pop(key, None)


# --------------------------------------------------
# LOGIN PAGE
# --------------------------------------------------

def show_login(supabase):

    st.title("Welcome back to Life OS")
    st.write("Log in to access your personal dashboard.")

    with st.form("login_form"):

        email = st.text_input("Email address")

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button("Login")

    if submitted:

        if not email or not password:
            st.error("Please enter your email and password.")
            return

        try:
            response = supabase.auth.sign_in_with_password({
                "email": email.strip(),
                "password": password
            })

            if save_user_session(response):
                st.success("Login successful!")
                st.rerun()

            st.error("Unable to create your login session.")

        except Exception as error:
            st.error("Login failed. Check your email and password.")
            st.caption(str(error))

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Create an account"):
            st.session_state["auth_page"] = "register"
            st.rerun()

    with col2:
        if st.button("Forgot password?"):
            st.session_state["auth_page"] = "forgot"
            st.rerun()


# --------------------------------------------------
# REGISTRATION PAGE
# --------------------------------------------------

def show_register(supabase):

    st.title("Create your Life OS account")
    st.write("Start organising your life in one place.")

    with st.form("register_form"):

        email = st.text_input("Email address")

        password = st.text_input(
            "Create password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm password",
            type="password"
        )

        submitted = st.form_submit_button("Create account")

    if submitted:

        if not email or not password or not confirm_password:
            st.error("Please complete all fields.")
            return

        if len(password) < 8:
            st.error("Password must contain at least 8 characters.")
            return

        if password != confirm_password:
            st.error("Passwords do not match.")
            return

        try:
            response = supabase.auth.sign_up({
                "email": email.strip(),
                "password": password
            })

            if response.session and save_user_session(response):
                st.success("Your account has been created!")
                st.rerun()
            else:
                st.success("Account created successfully!")
                st.info(
                    "Please check your email for a confirmation message. "
                    "After confirming, return here and log in."
                )

        except Exception as error:
            st.error("Registration failed.")
            st.caption(str(error))

    if st.button("Back to login"):
        st.session_state["auth_page"] = "login"
        st.rerun()


# --------------------------------------------------
# FORGOT PASSWORD PAGE
# --------------------------------------------------

def show_forgot_password(supabase):

    st.title("Forgot your password?")

    st.write(
        "Enter your registered email address. "
        "We will send you a password recovery code."
    )

    with st.form("forgot_password_form"):

        email = st.text_input("Registered email")

        submitted = st.form_submit_button("Send recovery code")

    if submitted:

        if not email:
            st.error("Please enter your registered email.")
            return

        try:
            supabase.auth.reset_password_for_email(email.strip())

            st.success("Recovery request submitted!")
            st.info(
                "Check your inbox for a new recovery code. "
                "Use the latest code on the password reset page."
            )

            st.session_state["reset_email"] = email.strip()
            st.session_state["auth_page"] = "reset"

        except Exception as error:
            st.error("Unable to request password recovery.")
            st.caption(str(error))

    if st.button("Back to login"):
        st.session_state["auth_page"] = "login"
        st.rerun()


# --------------------------------------------------
# PASSWORD RESET PAGE
# --------------------------------------------------

def show_password_reset(supabase):

    st.title("Reset your Life OS password")

    st.write("Enter the verification code sent to your email.")

    with st.form("password_reset_form"):

        email = st.text_input(
            "Registered email",
            value=st.session_state.get("reset_email", "")
        )

        otp = st.text_input(
            "6-digit verification code",
            max_chars=6
        )

        new_password = st.text_input(
            "New password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm new password",
            type="password"
        )

        submitted = st.form_submit_button("Update password")

    if submitted:

        if not email or not otp or not new_password or not confirm_password:
            st.error("Please complete all fields.")
            return

        if len(otp) != 6 or not otp.isdigit():
            st.error("Enter the valid 6-digit verification code.")
            return

        if len(new_password) < 8:
            st.error("Password must contain at least 8 characters.")
            return

        if new_password != confirm_password:
            st.error("Passwords do not match.")
            return

        try:
            response = supabase.auth.verify_otp({
                "email": email.strip(),
                "token": otp.strip(),
                "type": "recovery"
            })

            if not response.user:
                st.error("Verification failed. Request a fresh code.")
                return

            supabase.auth.update_user({
                "password": new_password
            })

            supabase.auth.sign_out()

            clear_user_session()

            st.success("Your password has been updated!")
            st.info("You can now log in using your new password.")

            st.session_state["auth_page"] = "login"

        except Exception as error:
            st.error("Password reset failed. Please try again.")
            st.caption(str(error))

    if st.button("Back to login"):
        st.session_state["auth_page"] = "login"
        st.rerun()


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

def show_logout(supabase):

    try:
        supabase.auth.sign_out()
    except Exception:
        pass

    clear_user_session()

    st.session_state["auth_page"] = "login"

    st.rerun()


# --------------------------------------------------
# AUTHENTICATION PAGE ROUTER
# --------------------------------------------------

def show_auth_page(supabase):

    if "auth_page" not in st.session_state:
        st.session_state["auth_page"] = "login"

    current_page = st.session_state["auth_page"]

    if current_page == "login":
        show_login(supabase)

    elif current_page == "register":
        show_register(supabase)

    elif current_page == "forgot":
        show_forgot_password(supabase)

    elif current_page == "reset":
        show_password_reset(supabase)

    else:
        st.session_state["auth_page"] = "login"
        st.rerun()
