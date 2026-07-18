"""
pages/prediction_page.py
---------------------------
The core feature: a full lifestyle input form, real-time ML inference
across the trained model, SHAP-based explainability, and a results
dashboard with all derived wellness metrics.
"""

from __future__ import annotations

import datetime as dt
import json

import plotly.graph_objects as go
import streamlit as st

from components.ui_helpers import metric_card, hero_header, risk_badge, section_header, RISK_COLORS
from config import (
    DEPARTMENTS, DIET_QUALITY_OPTIONS, FAMILY_SUPPORT_OPTIONS, PERSONALITY_TYPES,
    MOOD_OPTIONS, RELATIONSHIP_STATUS_OPTIONS,
)
from database.db import Prediction, get_session
from utils.explainability import explain_prediction, top_risk_factors, top_protective_factors
from utils.ml_pipeline import predict_single
from utils.session import current_user


def render_prediction_page() -> None:
    hero_header("🧠 AI Stress & Wellness Prediction", "Fill in today's lifestyle snapshot for an instant AI assessment")

    with st.form("prediction_form"):
        st.markdown("##### 👤 Personal Details")
        c1, c2, c3 = st.columns(3)
        with c1:
            age = st.slider("Age", 16, 30, 20)
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        with c2:
            department = st.selectbox("Department", DEPARTMENTS)
            semester = st.selectbox("Semester", [str(i) for i in range(1, 9)])
        with c3:
            cgpa = st.slider("CGPA", 0.0, 10.0, 7.5, 0.1)
            attendance = st.slider("Attendance (%)", 0, 100, 80)

        st.markdown("##### 📚 Academics")
        c1, c2, c3 = st.columns(3)
        with c1:
            study_hours = st.slider("Study Hours / day", 0.0, 12.0, 4.0, 0.5)
            assignments_per_week = st.slider("Assignments / week", 0, 10, 3)
        with c2:
            academic_pressure = st.slider("Academic Pressure (1-10)", 1, 10, 5)
            exam_frequency = st.slider("Exams / month", 0, 6, 2)
        with c3:
            part_time_job = st.selectbox("Part-time Job?", ["No", "Yes"])
            previous_stress_history = st.slider("Past Stress History (1-10)", 1, 10, 5)

        st.markdown("##### 🌙 Lifestyle & Wellbeing")
        c1, c2, c3 = st.columns(3)
        with c1:
            sleep_hours = st.slider("Sleep Hours / night", 0.0, 12.0, 6.5, 0.5)
            exercise_hours = st.slider("Exercise Hours / day", 0.0, 4.0, 0.5, 0.25)
        with c2:
            screen_time = st.slider("Screen Time / day (hrs)", 0.0, 16.0, 6.0, 0.5)
            meditation_minutes = st.slider("Meditation (min/day)", 0, 60, 5)
        with c3:
            water_intake_liters = st.slider("Water Intake (L/day)", 0.0, 5.0, 2.0, 0.25)
            diet_quality = st.selectbox("Diet Quality", DIET_QUALITY_OPTIONS)

        st.markdown("##### 📱 Digital Habits & Social")
        c1, c2, c3 = st.columns(3)
        with c1:
            social_media_hours = st.slider("Social Media (hrs/day)", 0.0, 10.0, 2.5, 0.5)
            gaming_hours = st.slider("Gaming (hrs/day)", 0.0, 8.0, 1.0, 0.5)
        with c2:
            internet_usage_hours = st.slider("Total Internet Use (hrs/day)", 0.0, 14.0, 5.0, 0.5)
            financial_stress = st.slider("Financial Stress (1-10)", 1, 10, 5)
        with c3:
            family_support = st.selectbox("Family Support", FAMILY_SUPPORT_OPTIONS)
            relationship_status = st.selectbox("Relationship Status", RELATIONSHIP_STATUS_OPTIONS)

        st.markdown("##### 🧩 Personality & Mood")
        c1, c2 = st.columns(2)
        with c1:
            personality_type = st.selectbox("Personality Type", PERSONALITY_TYPES)
        with c2:
            mood = st.selectbox("Current Mood", MOOD_OPTIONS)

        submitted = st.form_submit_button("🔮 Predict My Wellness", use_container_width=True)

    if not submitted:
        return

    student_input = {
        "age": age, "gender": gender, "department": department, "semester": semester,
        "cgpa": cgpa, "attendance": attendance, "study_hours": study_hours,
        "sleep_hours": sleep_hours, "screen_time": screen_time, "exercise_hours": exercise_hours,
        "meditation_minutes": meditation_minutes, "water_intake_liters": water_intake_liters,
        "social_media_hours": social_media_hours, "gaming_hours": gaming_hours,
        "diet_quality": diet_quality, "financial_stress": financial_stress,
        "family_support": family_support, "relationship_status": relationship_status,
        "part_time_job": part_time_job, "academic_pressure": academic_pressure,
        "assignments_per_week": assignments_per_week, "exam_frequency": exam_frequency,
        "internet_usage_hours": internet_usage_hours, "personality_type": personality_type,
        "mood": mood, "previous_stress_history": previous_stress_history,
    }

    with st.spinner("Running inference across the trained ensemble model..."):
        result = predict_single(student_input)

    st.session_state.last_prediction = result
    st.session_state.last_prediction_input = student_input
    _save_prediction_to_db(student_input, result)
    _render_results(result, student_input)


def _save_prediction_to_db(student_input: dict, result: dict) -> None:
    user = current_user()
    session = get_session()
    try:
        record = Prediction(
            user_id=user["id"],
            input_json=json.dumps(student_input),
            stress_level=result["stress_level"],
            stress_probability=result["confidence"],
            burnout_risk=result["burnout_risk"],
            wellness_score=result["wellness_score"],
            productivity_score=result["productivity_score"],
            lifestyle_score=result["lifestyle_score"],
            health_score=result["health_score"],
            model_used=result["model_used"],
            created_at=dt.datetime.utcnow(),
        )
        session.add(record)
        session.commit()
    finally:
        session.close()


def _render_results(result: dict, student_input: dict) -> None:
    st.markdown("---")
    section_header("📊 Prediction Results", "")

    level = result["stress_level"]
    color = RISK_COLORS.get(level, "#6B7280")

    st.markdown(f"""
    <div class="glass-card" style="text-align:center; padding:2rem; border-left: 6px solid {color};">
        <div class="metric-label">Predicted Stress Level</div>
        <div style="font-size:2.6rem; font-weight:800; color:{color};">{level}</div>
        <div>{risk_badge(level)} &nbsp; Confidence: <b>{result['confidence']}%</b> &nbsp;|&nbsp; Model: <b>{result['model_used']}</b></div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card("Burnout Risk", f"{result['burnout_risk']}", "/100", "🔥")
    with c2:
        metric_card("Wellness Score", f"{result['wellness_score']}", "/100", "💚")
    with c3:
        metric_card("Productivity", f"{result['productivity_score']}", "/100", "⚡")
    with c4:
        metric_card("Lifestyle Score", f"{result['lifestyle_score']}", "/100", "🌿")
    with c5:
        metric_card("Health Score", f"{result['health_score']}", "/100", "❤️")

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        metric_card("Depression Risk", f"{result['depression_risk']}", "/100", "🌧️")
    with c2:
        metric_card("Anxiety Risk", f"{result['anxiety_risk']}", "/100", "😰")
    with c3:
        metric_card("Sleep Quality", f"{result['sleep_quality']}", "/100", "😴")

    # --- Probability distribution radar ---
    st.markdown("<br>", unsafe_allow_html=True)
    col_a, col_b = st.columns(2)
    with col_a:
        section_header("Stress Class Probabilities", "")
        probs = result["stress_probabilities"]
        fig = go.Figure(go.Bar(
            x=list(probs.values()), y=list(probs.keys()), orientation="h",
            marker_color=[RISK_COLORS.get(k, "#6B7280") for k in probs.keys()],
            text=[f"{v}%" for v in probs.values()], textposition="outside",
        ))
        fig.update_layout(template="plotly_dark", height=300, margin=dict(l=10, r=10, t=10, b=10),
                           paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", xaxis_range=[0, 105])
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        section_header("Wellness Radar", "")
        categories = ["Burnout Risk", "Wellness", "Productivity", "Lifestyle", "Health"]
        values = [result["burnout_risk"], result["wellness_score"], result["productivity_score"],
                  result["lifestyle_score"], result["health_score"]]
        fig = go.Figure(go.Scatterpolar(r=values + [values[0]], theta=categories + [categories[0]],
                                         fill="toself", line_color="#6366F1"))
        fig.update_layout(template="plotly_dark", height=300, margin=dict(l=30, r=30, t=20, b=20),
                           paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                           polar=dict(radialaxis=dict(range=[0, 100])))
        st.plotly_chart(fig, use_container_width=True)

    # --- Explainability ---
    st.markdown("<br>", unsafe_allow_html=True)
    section_header("🔍 Why This Prediction? (Explainable AI)", "SHAP feature attributions for your specific result")

    try:
        model = result["raw_model"]
        X = result["transformed_features"]
        labels = list(result["stress_probabilities"].keys())
        predicted_idx = labels.index(result["stress_level"])
        shap_df = explain_prediction(model, X, predicted_idx)

        if not shap_df.empty:
            top = shap_df.head(10).iloc[::-1]
            fig = go.Figure(go.Bar(
                x=top["shap_value"], y=[f.replace("_", " ").title() for f in top["feature"]],
                orientation="h",
                marker_color=["#EF4444" if v > 0 else "#10B981" for v in top["shap_value"]],
            ))
            fig.update_layout(
                template="plotly_dark", height=380, margin=dict(l=10, r=10, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                xaxis_title="Impact on predicted stress class (red = increases, green = decreases)",
            )
            st.plotly_chart(fig, use_container_width=True)

            col_risk, col_protect = st.columns(2)
            with col_risk:
                st.markdown("**⚠️ Top factors increasing your stress**")
                for f in top_risk_factors(shap_df):
                    st.markdown(f"- {f['feature']}")
            with col_protect:
                st.markdown("**✅ Top factors protecting you**")
                for f in top_protective_factors(shap_df):
                    st.markdown(f"- {f['feature']}")
        else:
            st.info("Explainability data isn't available for this model run.")
    except Exception as exc:  # noqa: BLE001
        st.warning(f"Explainability visualization unavailable: {exc}")

    st.success("✅ Prediction saved to your history. Visit **Analytics** for trends or **Reports** to export a PDF.")
