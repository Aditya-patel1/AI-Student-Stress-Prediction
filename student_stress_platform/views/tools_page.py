"""
pages/tools_page.py
----------------------
Lightweight daily-use wellness tools: mood tracker + journal (persisted to
DB), BMI calculator, a simple session to-do list, and a Pomodoro timer.
These are intentionally simple, fully working utilities rather than the
full catalogue of trackers in the original spec (habit streaks, water/
sleep/exercise reminders, achievement badges, calendar) -- those follow
the same JournalEntry-style pattern and can be added incrementally.
"""

from __future__ import annotations

import datetime as dt

import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui_helpers import hero_header, section_header, metric_card
from database.db import JournalEntry, get_session
from utils.session import current_user


def render_tools_page() -> None:
    hero_header("🧰 Wellness Toolkit", "Daily-use tools to support healthy student habits")

    tab_mood, tab_bmi, tab_todo, tab_pomodoro = st.tabs(
        ["📝 Mood Tracker & Journal", "⚖️ BMI Calculator", "✅ To-Do List", "⏱️ Pomodoro Timer"]
    )

    with tab_mood:
        _render_mood_journal()
    with tab_bmi:
        _render_bmi_calculator()
    with tab_todo:
        _render_todo_list()
    with tab_pomodoro:
        _render_pomodoro()


def _render_mood_journal() -> None:
    user = current_user()
    section_header("How are you feeling today?", "")

    with st.form("journal_form", clear_on_submit=True):
        mood = st.select_slider("Mood", ["Very Low", "Low", "Neutral", "Good", "Excellent"], value="Neutral")
        note = st.text_area("Journal entry (optional)", placeholder="What's on your mind today?")
        submitted = st.form_submit_button("Save Entry", use_container_width=True)

    if submitted:
        session = get_session()
        try:
            session.add(JournalEntry(user_id=user["id"], mood=mood, note=note))
            session.commit()
            st.success("Entry saved!")
        finally:
            session.close()

    session = get_session()
    try:
        entries = (
            session.query(JournalEntry)
            .filter(JournalEntry.user_id == user["id"])
            .order_by(JournalEntry.created_at.desc())
            .limit(30)
            .all()
        )
    finally:
        session.close()

    if entries:
        section_header("Mood History", "")
        df = pd.DataFrame([{"date": e.created_at, "mood": e.mood} for e in entries])
        mood_order = {"Very Low": 1, "Low": 2, "Neutral": 3, "Good": 4, "Excellent": 5}
        df["mood_score"] = df["mood"].map(mood_order)
        fig = px.line(df.sort_values("date"), x="date", y="mood_score", markers=True)
        fig.update_yaxes(tickvals=list(mood_order.values()), ticktext=list(mood_order.keys()))
        fig.update_layout(template="plotly_dark", height=320, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

        section_header("Past Entries", "")
        for e in entries[:10]:
            st.markdown(f"""
            <div class="glass-card" style="margin-bottom:0.6rem; padding:0.8rem 1.1rem;">
                <b>{e.mood}</b> &nbsp; <span style="opacity:0.6;">{e.created_at.strftime('%d %b %Y, %I:%M %p')}</span>
                <br>{e.note or ''}
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No journal entries yet. Log your first mood above.")


def _render_bmi_calculator() -> None:
    section_header("BMI Calculator", "")
    c1, c2 = st.columns(2)
    with c1:
        weight_kg = st.number_input("Weight (kg)", 20.0, 200.0, 65.0, 0.5)
    with c2:
        height_cm = st.number_input("Height (cm)", 100.0, 230.0, 170.0, 0.5)

    height_m = height_cm / 100
    bmi = weight_kg / (height_m ** 2) if height_m > 0 else 0

    if bmi < 18.5:
        category, color = "Underweight", "#F59E0B"
    elif bmi < 25:
        category, color = "Normal weight", "#10B981"
    elif bmi < 30:
        category, color = "Overweight", "#F59E0B"
    else:
        category, color = "Obese", "#EF4444"

    st.markdown(f"""
    <div class="glass-card" style="text-align:center; border-left:6px solid {color};">
        <div class="metric-label">Your BMI</div>
        <div style="font-size:2.4rem; font-weight:800; color:{color};">{bmi:.1f}</div>
        <div>{category}</div>
    </div>
    """, unsafe_allow_html=True)
    st.caption("BMI is a general screening tool, not a diagnostic measure. Consult a healthcare provider for a full assessment.")


def _render_todo_list() -> None:
    section_header("Today's To-Do List", "Session-based — clears when you close the app")
    if "todo_items" not in st.session_state:
        st.session_state.todo_items = []

    with st.form("todo_form", clear_on_submit=True):
        c1, c2 = st.columns([4, 1])
        with c1:
            new_task = st.text_input("Add a task", label_visibility="collapsed", placeholder="e.g. Finish DBMS assignment")
        with c2:
            add = st.form_submit_button("Add", use_container_width=True)
    if add and new_task:
        st.session_state.todo_items.append({"task": new_task, "done": False})

    for i, item in enumerate(st.session_state.todo_items):
        c1, c2 = st.columns([5, 1])
        with c1:
            st.session_state.todo_items[i]["done"] = st.checkbox(
                item["task"], value=item["done"], key=f"todo_{i}"
            )
        with c2:
            if st.button("🗑️", key=f"del_{i}"):
                st.session_state.todo_items.pop(i)
                st.rerun()

    if st.session_state.todo_items:
        done_count = sum(1 for i in st.session_state.todo_items if i["done"])
        st.progress(done_count / len(st.session_state.todo_items))
        st.caption(f"{done_count}/{len(st.session_state.todo_items)} tasks complete")


def _render_pomodoro() -> None:
    section_header("Pomodoro Timer", "25-minute focus sessions with 5-minute breaks")
    if "pomodoro_end" not in st.session_state:
        st.session_state.pomodoro_end = None
        st.session_state.pomodoro_mode = "Focus"

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("▶️ Start 25-min Focus", use_container_width=True):
            st.session_state.pomodoro_end = dt.datetime.now() + dt.timedelta(minutes=25)
            st.session_state.pomodoro_mode = "Focus"
    with c2:
        if st.button("☕ Start 5-min Break", use_container_width=True):
            st.session_state.pomodoro_end = dt.datetime.now() + dt.timedelta(minutes=5)
            st.session_state.pomodoro_mode = "Break"
    with c3:
        if st.button("⏹️ Reset", use_container_width=True):
            st.session_state.pomodoro_end = None

    if st.session_state.pomodoro_end:
        remaining = st.session_state.pomodoro_end - dt.datetime.now()
        if remaining.total_seconds() > 0:
            mins, secs = divmod(int(remaining.total_seconds()), 60)
            st.markdown(f"""
            <div class="glass-card" style="text-align:center;">
                <div class="metric-label">{st.session_state.pomodoro_mode} session</div>
                <div style="font-size:3rem; font-weight:800;">{mins:02d}:{secs:02d}</div>
            </div>
            """, unsafe_allow_html=True)
            st.caption("Refresh or interact with the page to update the countdown.")
        else:
            st.success(f"⏰ {st.session_state.pomodoro_mode} session complete!")
            st.session_state.pomodoro_end = None
    else:
        st.info("Start a focus or break session above.")
