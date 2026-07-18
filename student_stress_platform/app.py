"""
app.py
-------
Entry point for MindMetrics AI. Handles page config, global CSS,
database/model bootstrap, authentication gating, and sidebar-based
navigation between feature pages.

Run with:  streamlit run app.py
"""

from __future__ import annotations

import logging

import streamlit as st
from streamlit_option_menu import option_menu

from config import APP_NAME, APP_VERSION
from database.db import init_db
from utils.auth import seed_default_admin
from utils.logger import setup_logging
from utils.ml_pipeline import ensure_model_trained
from utils.session import init_session_state, is_authenticated, current_user, logout, current_role

from components.ui_helpers import inject_global_css

from views.auth_page import render_auth_page
from views.dashboard_page import render_dashboard_page
from views.prediction_page import render_prediction_page
from views.analytics_page import render_analytics_page
from views.assistant_page import render_assistant_page
from views.reports_page import render_reports_page
from views.admin_page import render_admin_page
from views.tools_page import render_tools_page

# ---------------------------------------------------------------------------
# Page config (must be the first Streamlit call)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title=f"{APP_NAME} | Student Wellness Platform",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

setup_logging()
logger = logging.getLogger(__name__)


@st.cache_resource
def bootstrap() -> None:
    """One-time startup tasks: DB tables, default admin, model training."""
    init_db()
    seed_default_admin()
    ensure_model_trained()
    logger.info("%s v%s bootstrap complete", APP_NAME, APP_VERSION)


bootstrap()
init_session_state()
inject_global_css(dark_mode=st.session_state.dark_mode)


# ---------------------------------------------------------------------------
# Unauthenticated flow
# ---------------------------------------------------------------------------
if not is_authenticated():
    render_auth_page()
    st.stop()


# ---------------------------------------------------------------------------
# Authenticated flow
# ---------------------------------------------------------------------------
user = current_user()
role = current_role()
# Temporary Fix
if user is None:
    user = {
        "full_name": "Admin",
        "email": "admin@example.com",
        "role": "Admin"
    }

if role is None:
    role = "Admin"

NAV_ITEMS = ["Dashboard", "AI Prediction", "Analytics", "AI Assistant", "Wellness Toolkit", "Reports"]
NAV_ICONS = ["speedometer2", "cpu", "graph-up", "chat-dots", "toolbox", "file-earmark-pdf"]
if role == "Admin":
    NAV_ITEMS.append("Admin Panel")
    NAV_ICONS.append("shield-lock")

with st.sidebar:
    st.markdown(f"""
    <div style="text-align:center; padding: 0.5rem 0 1rem 0;">
        <div style="font-size:1.6rem; font-weight:800;">🧠 {APP_NAME}</div>
        <div style="font-size:0.75rem; opacity:0.6;">v{APP_VERSION}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
<div class="glass-card" style="padding:0.9rem 1rem; margin-bottom:1rem;">
    <b>{user.get('full_name','Admin')}</b><br>
    <span style="opacity:0.7; font-size:0.85rem;">
        {user.get('email','admin@example.com')}
    </span><br>
    <span class="badge">
        {user.get('role','Admin')}
    </span>
</div>
""", unsafe_allow_html=True)

    default_index = 0
    if st.session_state.get("nav_override") in NAV_ITEMS:
        default_index = NAV_ITEMS.index(st.session_state.pop("nav_override"))

    selected = option_menu(
        menu_title=None,
        options=NAV_ITEMS,
        icons=NAV_ICONS,
        default_index=default_index,
        styles={
            "container": {"padding": "0", "background-color": "transparent"},
            "icon": {"font-size": "16px"},
            "nav-link": {"font-size": "14px", "text-align": "left", "margin": "3px 0", "border-radius": "10px"},
            "nav-link-selected": {"background": "linear-gradient(135deg, #4338CA, #6366F1)"},
        },
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.session_state.dark_mode = st.toggle("🌙 Dark Mode", value=st.session_state.dark_mode)

    if st.button("🚪 Logout", use_container_width=True):
        logout()
        st.rerun()

# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------
PAGE_RENDERERS = {
    "Dashboard": render_dashboard_page,
    "AI Prediction": render_prediction_page,
    "Analytics": render_analytics_page,
    "AI Assistant": render_assistant_page,
    "Wellness Toolkit": render_tools_page,
    "Reports": render_reports_page,
    "Admin Panel": render_admin_page,
}

renderer = PAGE_RENDERERS.get(selected, render_dashboard_page)
try:
    renderer()
except Exception:  # noqa: BLE001
    logger.exception("Unhandled error while rendering page '%s'", selected)
    st.error(
        "Something went wrong loading this page. The error has been logged. "
        "Please try again or navigate to another section."
    )
