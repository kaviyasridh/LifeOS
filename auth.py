
import streamlit as st


def show_auth_page(supabase):

    # ---------------- PAGE STYLING ----------------

    st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #F9F6FF, #FCEFFA);
    }

    [data-testid="stSidebar"] {
        display: none;
    }

    .login-heading {
        text-align: center;
        color: #493B70;
        font-size: 38px;
        font-weight: 750;
        margin-bottom: 5px;
    }

    .login-subtitle {
        text-align: center;
        color: #887B9D;
        margin-bottom: 25px;
    }

    .brand-panel {
        background: linear-gradient(145deg, #7963B6, #C59ACF);
        padding: 45px 30px;
        border-radius: 22px;
        color: white;
        min-height: 450px;
    }

    .brand-panel h1 {
        color: white;
        font-size: 38px;
    }

    .brand-panel p {
        color: white;
        font-size: 17px;
        line-height: 1.8;
    }

    div.stButton > button[kind="primary"] {
        background-color: #7963B6;
        border: none;
        border-radius: 10px;
        color: white;
        height: 45px;
        font-weight: 600;
    }

    div.stButton > button[kind="primary"]:hover {
        background-color: #604B99;
        color: white;
    }
    </style>
    """, unsafe_allow_html=True)

    # ---------------- MAIN LAYOUT ----------------

    left, right = st.columns([1, 1.15], gap="large")

    with left:

        st.markdown("""
        <div class="brand-panel">
            <h1>🌸 Life OS</h1>
            <br>
            <h2>Make space for what matters.</h2>
            <p>
                Your personal space to organize your tasks,
                build habits, achieve goals and take care
                of yourself.
            </p>
            <br>
            <h3>✨ Plan. Grow. Thrive.</h3>
        </div>
        """, unsafe_allow_html=True)

    with right:

        st.markdown(
            '<div class="login-heading">Welcome Back!</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="login-subtitle">'
            'Sign in to continue your journey.'
            '</div>',
            unsafe_allow_html=True
        )

        login_tab, signup_tab, reset_tab = st.tabs([
            "Sign In",
            "Create Account",
            "Forgot Password"
        ])

        # ==================================================
        # SIGN IN
        # ==================================================

        with login_tab:

            with st.form("login_form"):

                email = st.text_input(
                    "Email Address",
                    placeholder="you@example.com"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password"
                )

                submitted = st.form_submit_button(
                    "Sign In →",
                    use_container_width=True,
                    type="primary"
                )

                if submitted:

                    if not email.strip() or not password:
                        st.warning(
                            "Please enter your email and password."
                        )

                    else:
                        try:

                            response = supabase.auth.sign_in_with_password({
                                "email": email.strip(),
                                "password": password
                            })

                            if response.user:

                                st.session_state["authenticated_user"] = response.user

                                st.success(
                                    "Login successful! Welcome to Life OS."
                                )

                                st.rerun()

                            else:
                                st.error("Unable to authenticate. Please try again.")

                        except Exception as e:

                            st.error("Account registration failed.")
  
                            st.exception(e)
        # ==================================================
        # CREATE ACCOUNT
        # ==================================================

        with signup_tab:

            st.subheader("Create your Life OS account")

            with st.form("signup_form"):

                new_email = st.text_input(
                    "Email Address",
                    placeholder="you@example.com",
                    key="signup_email"
                )

                new_password = st.text_input(
                    "Create Password",
                    type="password",
                    key="signup_password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                signup = st.form_submit_button(
                    "Create Account",
                    use_container_width=True,
                    type="primary"
                )

                if signup:

                    if not new_email.strip() or not new_password or not confirm_password:

                        st.warning("Please complete all fields.")

                    elif new_password != confirm_password:

                        st.error("Passwords do not match.")

                    elif len(new_password) < 8:

                        st.warning(
                            "Password must contain at least 8 characters."
                        )

                    else:

                        try:

                            response = supabase.auth.sign_up({
                                "email": new_email.strip(),
                                "password": new_password
                            })

                            if response.user and response.session:

                                st.session_state["authenticated_user"] = response.user

                                st.success(
                                    "Account created successfully!"
                                )

                                st.rerun()

                            elif response.user:

                                st.success(
                                    "Account created! Please verify your "
                                    "email before signing in."
                                )

                            else:

                                st.error(
                                    "Unable to create your account. "
                                    "Please try again."
                                )

                        except Exception as e:

                            st.error("Account registration failed.")

                            st.error(f"Supabase error: {str(e)}")
        # ==================================================
        # FORGOT PASSWORD
        # ==================================================

        with reset_tab:

            st.subheader("Reset your password")

            with st.form("reset_form"):

                reset_email = st.text_input(
                    "Registered Email Address",
                    placeholder="you@example.com"
                )

                reset = st.form_submit_button(
                    "Send Reset Link",
                    use_container_width=True,
                    type="primary"
                )

                if reset:

                    if not reset_email.strip():

                        st.warning(
                            "Please enter your registered email."
                        )

                    else:

                        try:

                            supabase.auth.reset_password_for_email(
                                reset_email.strip()
                            )

                            st.success(
                                "If the account exists, a password reset "
                                "email will be sent."
                            )

                        except Exception as e:

                            st.error(
                                "Unable to send reset email. "
                                "Please try again."
                            )

                            st.caption(str(e))

        # ---------------- FOOTER ----------------

        st.markdown("---")

        st.caption(
            "🔒 Your personal space is protected by Supabase Authentication."
        )
