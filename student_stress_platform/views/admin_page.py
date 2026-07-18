"""
pages/admin_page.py
----------------------
Admin-only panel: manage users (activate/deactivate/delete), view
platform-wide analytics, most common risk factors, and a wellness
leaderboard. Access is gated in app.py based on session role.
"""

from __future__ import annotations

import io

import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui_helpers import hero_header, section_header, metric_card
from database.db import User, Prediction, LoginHistory, get_session


def render_admin_page() -> None:
    hero_header("🛡️ Admin Panel", "Platform-wide management and analytics")

    tab_overview, tab_users, tab_leaderboard, tab_export = st.tabs(
        ["📊 Overview", "👥 Manage Users", "🏆 Leaderboard", "💾 Export Database"]
    )

    with tab_overview:
        _render_overview()
    with tab_users:
        _render_user_management()
    with tab_leaderboard:
        _render_leaderboard()
    with tab_export:
        _render_export()


def _render_overview() -> None:
    session = get_session()
    try:
        total_users = session.query(User).count()
        total_students = session.query(User).filter(User.role == "Student").count()
        total_predictions = session.query(Prediction).count()
        total_logins = session.query(LoginHistory).count()
        failed_logins = session.query(LoginHistory).filter(LoginHistory.success == False).count()  # noqa: E712

        risk_rows = session.query(Prediction.stress_level).all()
    finally:
        session.close()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Total Users", str(total_users), f"{total_students} students", "👥")
    with c2:
        metric_card("Total Predictions", str(total_predictions), "All-time", "📊")
    with c3:
        metric_card("Login Attempts", str(total_logins), f"{failed_logins} failed", "🔐")
    with c4:
        rate = f"{(failed_logins / total_logins * 100):.0f}%" if total_logins else "0%"
        metric_card("Failed Login Rate", rate, "", "⚠️")

    st.markdown("<br>", unsafe_allow_html=True)
    section_header("Most Common Risk Levels Platform-Wide", "")
    if risk_rows:
        df = pd.DataFrame(risk_rows, columns=["stress_level"])
        counts = df["stress_level"].value_counts()
        fig = px.bar(x=counts.index, y=counts.values, color=counts.index,
                     color_discrete_map={"Low": "#10B981", "Moderate": "#F59E0B", "High": "#EF4444", "Severe": "#DC2626"},
                     labels={"x": "Stress Level", "y": "Count"})
        fig.update_layout(template="plotly_dark", height=360, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No predictions recorded yet across the platform.")


def _render_user_management() -> None:
    section_header("All Users", "")
    session = get_session()
    try:
        users = session.query(User).order_by(User.created_at.desc()).all()
        user_rows = [{
            "ID": u.id, "Name": u.full_name, "Email": u.email, "Role": u.role,
            "Active": u.is_active, "Joined": u.created_at.strftime("%Y-%m-%d") if u.created_at else "",
            "Last Login": u.last_login.strftime("%Y-%m-%d %H:%M") if u.last_login else "Never",
        } for u in users]
    finally:
        session.close()

    df = pd.DataFrame(user_rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.markdown("<br>", unsafe_allow_html=True)
    section_header("Update a User", "")
    if not user_rows:
        return

    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        selected_email = st.selectbox("Select user by email", [u["Email"] for u in user_rows])
    with col2:
        action = st.selectbox("Action", ["Activate", "Deactivate", "Delete"])
    with col3:
        st.write("")
        st.write("")
        confirm = st.button("Apply", use_container_width=True)

    if confirm:
        session = get_session()
        try:
            user = session.query(User).filter(User.email == selected_email).first()
            if not user:
                st.error("User not found.")
            elif action == "Delete":
                session.delete(user)
                session.commit()
                st.success(f"Deleted {selected_email}.")
                st.rerun()
            else:
                user.is_active = action == "Activate"
                session.commit()
                st.success(f"{action}d {selected_email}.")
                st.rerun()
        finally:
            session.close()


def _render_leaderboard() -> None:
    section_header("Wellness Leaderboard", "Students ranked by average wellness score (higher is better)")
    session = get_session()
    try:
        rows = (
            session.query(User.full_name, Prediction.wellness_score)
            .join(Prediction, Prediction.user_id == User.id)
            .filter(User.role == "Student")
            .all()
        )
    finally:
        session.close()

    if not rows:
        st.info("No student predictions recorded yet.")
        return

    df = pd.DataFrame(rows, columns=["Student", "Wellness Score"])
    leaderboard = (
        df.groupby("Student")["Wellness Score"]
        .mean().round(1).sort_values(ascending=False)
        .reset_index()
    )
    leaderboard.index += 1
    leaderboard.index.name = "Rank"
    st.dataframe(leaderboard, use_container_width=True)


def _render_export() -> None:
    section_header("Export Full Database", "")
    session = get_session()
    try:
        users = pd.read_sql(session.query(User).statement, session.bind)
        predictions = pd.read_sql(session.query(Prediction).statement, session.bind)
        logins = pd.read_sql(session.query(LoginHistory).statement, session.bind)
    finally:
        session.close()

    users = users.drop(columns=["password_hash"], errors="ignore")

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        users.to_excel(writer, index=False, sheet_name="Users")
        predictions.to_excel(writer, index=False, sheet_name="Predictions")
        logins.to_excel(writer, index=False, sheet_name="LoginHistory")

    st.download_button(
        "⬇️ Download Full Database (Excel)", data=buffer.getvalue(),
        file_name="platform_database_export.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
    st.caption("Password hashes are excluded from exports for security.")
