"""
pages/dashboard_page.py
--------------------------
The landing page after login: live clock/date, quick-glance wellness
metrics from the most recent prediction, recent activity feed, and
shortcuts into the rest of the app.
"""

from __future__ import annotations

import datetime as dt

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui_helpers import metric_card, hero_header, risk_badge, section_header
from database.db import Prediction, get_session
from utils.session import current_user


def render_dashboard_page() -> None:
    user = current_user()
    now = dt.datetime.now()

    hero_header(
        f"Welcome back, {user['full_name'].split(' ')[0]} 👋",
        f"{now.strftime('%A, %d %B %Y')}  •  {now.strftime('%I:%M %p')}  •  Role: {user['role']}",
    )

    session = get_session()
    try:
        latest = (
            session.query(Prediction)
            .filter(Prediction.user_id == user["id"])
            .order_by(Prediction.created_at.desc())
            .first()
        )
        history = (
            session.query(Prediction)
            .filter(Prediction.user_id == user["id"])
            .order_by(Prediction.created_at.desc())
            .limit(10)
            .all()
        )
        total_predictions = session.query(Prediction).filter(Prediction.user_id == user["id"]).count()
    finally:
        session.close()

    # --- Quick stat cards ---
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        val = latest.stress_level if latest else "—"
        metric_card("Latest Stress Level", val, risk_badge(val) if latest else "No data yet", "🧠")
    with c2:
        val = f"{latest.wellness_score:.0f}/100" if latest else "—"
        metric_card("Wellness Score", val, "Higher is better", "💚")
    with c3:
        val = f"{latest.burnout_risk:.0f}/100" if latest else "—"
        metric_card("Burnout Risk", val, "Lower is better", "🔥")
    with c4:
        metric_card("Total Assessments", str(total_predictions), "All-time", "📊")

    st.markdown("<br>", unsafe_allow_html=True)

    col_left, col_right = st.columns([2, 1])

    with col_left:
        section_header("Recent Trend", "Your last 10 wellness assessments")
        if history:
            df = pd.DataFrame([{
                "date": h.created_at.strftime("%m-%d %H:%M"),
                "Wellness": h.wellness_score,
                "Burnout Risk": h.burnout_risk,
                "Productivity": h.productivity_score,
            } for h in reversed(history)])

            fig = go.Figure()
            for col, color in [("Wellness", "#10B981"), ("Burnout Risk", "#EF4444"), ("Productivity", "#6366F1")]:
                fig.add_trace(go.Scatter(x=df["date"], y=df[col], mode="lines+markers", name=col, line=dict(width=3, color=color)))
            fig.update_layout(
                template="plotly_dark", height=360, margin=dict(l=10, r=10, t=30, b=10),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No assessments yet. Head to **AI Prediction** in the sidebar to run your first check-in.")

    with col_right:
        section_header("🔔 Notifications", "")
        notes = []
        if latest and latest.stress_level in ("High", "Severe"):
            notes.append(("⚠️", f"Your last stress level was **{latest.stress_level}**. Consider visiting the AI Assistant for tips."))
        if latest and latest.wellness_score < 50:
            notes.append(("💧", "Your wellness score is trending low — check the Sleep & Diet tips in Assistant."))
        if total_predictions == 0:
            notes.append(("👋", "Run your first prediction to unlock personalized insights."))
        if not notes:
            notes.append(("✅", "You're all caught up. Keep up the healthy habits!"))

        for icon, text in notes:
            st.markdown(f"""
            <div class="glass-card" style="margin-bottom:0.7rem; padding:0.9rem 1.1rem;">
                {icon} &nbsp; {text}
            </div>
            """, unsafe_allow_html=True)

        section_header("Quick Actions", "")
        if st.button("🧠 Run New Prediction", use_container_width=True):
            st.session_state.nav_override = "AI Prediction"
            st.rerun()
        if st.button("💬 Talk to AI Assistant", use_container_width=True):
            st.session_state.nav_override = "AI Assistant"
            st.rerun()
        if st.button("📄 Generate Report", use_container_width=True):
            st.session_state.nav_override = "Reports"
            st.rerun()
