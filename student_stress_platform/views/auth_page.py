"""
pages/auth_page.py
--------------------
Handles the unauthenticated experience: Login, Sign Up, and Forgot Password
(with a mock OTP flow), rendered in a centered card with tabs.
"""

from __future__ import annotations

import streamlit as st

from config import APP_NAME, APP_TAGLINE
from utils import auth
from utils.session import login


def render_auth_page() -> None:
    st.markdown(f"""
    <div style="text-align:center; margin-top: 2rem; margin-bottom: 1.5rem;">
        <div class="hero-title" style="font-size:2.6rem;">🧠 {APP_NAME}</div>
        <div class="hero-subtitle">{APP_TAGLINE}</div>
    </div>
    """, unsafe_allow_html=True)

    left, mid, right = st.columns([1, 1.4, 1])
    with mid:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        tab_login, tab_signup, tab_forgot = st.tabs(["🔐 Login", "📝 Sign Up", "❓ Forgot Password"])

        with tab_login:
            _render_login_tab()
        with tab_signup:
            _render_signup_tab()
        with tab_forgot:
            _render_forgot_password_tab()
        st.markdown('</div>', unsafe_allow_html=True)


def _render_login_tab() -> None:
    with st.form("login_form", clear_on_submit=False):
        email = st.text_input("Email", placeholder="you@university.edu")
        password = st.text_input("Password", type="password", placeholder="••••••••")
        col1, col2 = st.columns([1, 1])
        with col1:
            remember_me = st.checkbox("Remember me", value=True)
        with col2:
            st.markdown("<div style='text-align:right; padding-top:6px;'>Use the Forgot Password tab &rarr;</div>", unsafe_allow_html=True)
        submitted = st.form_submit_button("Sign In", use_container_width=True)

    if submitted:
        if not email or not password:
            st.error("Please enter both email and password.")
            return
        success, message, user = auth.login_user(email, password)
        if success:
            login(user)
            st.session_state.remember_me = remember_me
            st.success(message)
            st.rerun()
        else:
            st.error(message)


def _render_signup_tab() -> None:
    with st.form("signup_form"):
        full_name = st.text_input("Full Name", placeholder="Jane Doe")
        email = st.text_input("Email", placeholder="you@university.edu", key="signup_email")
        role = st.selectbox("I am a...", ["Student", "Faculty", "Admin"])
        password = st.text_input("Password", type="password", key="signup_pw")
        confirm_password = st.text_input("Confirm Password", type="password", key="signup_pw2")
        st.caption("Password must be 8+ characters with an uppercase letter, lowercase letter, and a digit.")
        submitted = st.form_submit_button("Create Account", use_container_width=True)

    if submitted:
        if password != confirm_password:
            st.error("Passwords do not match.")
            return
        success, message = auth.signup_user(full_name, email, password, role)
        if success:
            st.success(message)
        else:
            st.error(message)


def _render_forgot_password_tab() -> None:
    st.caption("Enter your email to receive a (simulated) one-time password.")
    email = st.text_input("Registered Email", key="forgot_email")

    if st.button("Send OTP", use_container_width=True):
        if not email:
            st.error("Please enter your email.")
        else:
            otp = auth.generate_mock_otp()
            st.session_state.otp_pending = email.strip().lower()
            st.session_state.otp_code = otp
            st.info(f"📩 Mock OTP sent! (For demo purposes, your OTP is: **{otp}**)")

    if st.session_state.get("otp_pending"):
        st.divider()
        entered_otp = st.text_input("Enter OTP", key="otp_input")
        new_password = st.text_input("New Password", type="password", key="new_pw")
        if st.button("Reset Password", use_container_width=True):
            if entered_otp != st.session_state.get("otp_code"):
                st.error("Incorrect OTP. Please try again.")
            else:
                success, message = auth.reset_password(st.session_state.otp_pending, new_password)
                if success:
                    st.success(message)
                    st.session_state.otp_pending = None
                    st.session_state.otp_code = None
                else:
                    st.error(message)
