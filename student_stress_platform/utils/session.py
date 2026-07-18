"""
utils/session.py
------------------
Thin wrapper around st.session_state for auth and UI-preference state,
so pages don't repeat the same key names and defaults everywhere.
"""

from __future__ import annotations

import streamlit as st

_DEFAULTS = {
    "authenticated": False,
    "user": None,          # dict: id, full_name, email, role
    "dark_mode": True,
    "otp_pending": None,   # email waiting on OTP verification
    "otp_code": None,
    "chat_history": [],
    "last_prediction": None,
}


def init_session_state() -> None:
    for key, default in _DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default


def login(user: dict) -> None:
    st.session_state.authenticated = True
    st.session_state.user = user


def logout() -> None:
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.chat_history = []
    st.session_state.last_prediction = None


def is_authenticated() -> bool:
    return bool(st.session_state.get("authenticated"))


def current_user() -> dict | None:
    return st.session_state.get("user")


def current_role() -> str | None:
    user = current_user()
    return user["role"] if user else None
