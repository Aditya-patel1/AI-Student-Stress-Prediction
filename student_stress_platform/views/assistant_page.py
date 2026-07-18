"""
pages/assistant_page.py
--------------------------
Gemini-powered chatbot plus one-click personalized recommendation
generators (stress reduction, diet, sleep, study schedule, workout,
exam prep, time management) grounded in the student's latest prediction.
"""

from __future__ import annotations

import streamlit as st

from components.ui_helpers import hero_header, section_header
from utils import gemini_assistant as gemini


def render_assistant_page() -> None:
    hero_header("💬 AI Wellness Assistant", "Powered by Google Gemini — chat, get tips, or generate a personalized plan")

    if not gemini.is_configured():
        st.warning(
            "⚙️ The AI assistant is running in **offline mode** because no `GEMINI_API_KEY` is set. "
            "Add one to your `.env` file to unlock live chat and AI-generated plans. "
            "General tips are still available below.",
            icon="⚠️",
        )

    tab_chat, tab_reco = st.tabs(["💬 Chat", "🎯 Personalized Recommendations"])

    with tab_chat:
        _render_chat_tab()
    with tab_reco:
        _render_recommendations_tab()


def _render_chat_tab() -> None:
    for msg in st.session_state.chat_history:
        with st.chat_message("user" if msg["role"] == "user" else "assistant"):
            st.markdown(msg["content"])

    prompt = st.chat_input("Ask about stress management, study tips, sleep advice...")
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                reply = gemini.chat(prompt, history=st.session_state.chat_history[:-1])
            st.markdown(reply)
        st.session_state.chat_history.append({"role": "model", "content": reply})

    quick_prompts = [
        "How can I manage exam stress?",
        "Suggest a healthy sleep routine",
        "Give me a quick workout for busy students",
        "How do I stop procrastinating?",
    ]
    st.markdown("###### Quick prompts")
    cols = st.columns(len(quick_prompts))
    for col, qp in zip(cols, quick_prompts):
        if col.button(qp, use_container_width=True):
            st.session_state.chat_history.append({"role": "user", "content": qp})
            reply = gemini.chat(qp, history=st.session_state.chat_history[:-1])
            st.session_state.chat_history.append({"role": "model", "content": reply})
            st.rerun()


def _render_recommendations_tab() -> None:
    prediction = st.session_state.get("last_prediction")
    student_input = st.session_state.get("last_prediction_input")

    if not prediction or not student_input:
        st.info("Run a prediction on the **AI Prediction** page first to get a plan tailored to your current results.")
        return

    section_header("Your Personalized Plan", "Generated from your latest wellness prediction")
    if st.button("✨ Generate AI Recommendations", use_container_width=True):
        with st.spinner("Generating your personalized plan with Gemini..."):
            recs = gemini.generate_recommendations(prediction, student_input)
        st.session_state.ai_recommendations = recs

    if st.session_state.get("ai_recommendations"):
        st.markdown(f'<div class="glass-card">{st.session_state.ai_recommendations}</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    section_header("Quick Reference Tips", "Always-available general guidance")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""**🧘 Stress Reduction**
- Try 4-7-8 breathing before study sessions
- Break tasks into 25-minute focused blocks
- Take a 5-minute walk every 90 minutes""")
    with c2:
        st.markdown("""**😴 Sleep Advice**
- Keep a consistent sleep/wake time
- Avoid screens 30 min before bed
- Aim for 7-8 hours nightly""")
    with c3:
        st.markdown("""**🍎 Diet & Movement**
- Stay hydrated: 2-3L water/day
- Favor whole foods over ultra-processed snacks
- 20-30 min of movement, most days""")
