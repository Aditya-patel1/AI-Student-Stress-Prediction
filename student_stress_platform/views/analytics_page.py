"""
pages/analytics_page.py
--------------------------
Deeper visual analytics: personal trend history, correlation heatmap on
recent inputs, stress distribution, and the ML model comparison leaderboard
(accuracy / precision / recall / F1 / confusion matrix).
"""

from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.ui_helpers import hero_header, section_header, metric_card
from database.db import Prediction, get_session
from utils.ml_pipeline import ensure_model_trained, train_all_models
from utils.session import current_user


def render_analytics_page() -> None:
    hero_header("📈 Analytics & Insights", "Track your trends over time and inspect the underlying ML models")

    tab_personal, tab_models = st.tabs(["👤 Personal Analytics", "🤖 Model Comparison"])

    with tab_personal:
        _render_personal_analytics()
    with tab_models:
        _render_model_comparison()


def _render_personal_analytics() -> None:
    user = current_user()
    session = get_session()
    try:
        records = (
            session.query(Prediction)
            .filter(Prediction.user_id == user["id"])
            .order_by(Prediction.created_at.asc())
            .all()
        )
    finally:
        session.close()

    if not records:
        st.info("No prediction history yet. Run an assessment on the **AI Prediction** page first.")
        return

    df = pd.DataFrame([{
        "date": r.created_at,
        "stress_level": r.stress_level,
        "wellness_score": r.wellness_score,
        "burnout_risk": r.burnout_risk,
        "productivity_score": r.productivity_score,
        "lifestyle_score": r.lifestyle_score,
        "health_score": r.health_score,
        **json.loads(r.input_json),
    } for r in records])

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Assessments", str(len(df)), "", "📝")
    with c2:
        metric_card("Avg Wellness", f"{df['wellness_score'].mean():.0f}", "/100", "💚")
    with c3:
        metric_card("Avg Burnout Risk", f"{df['burnout_risk'].mean():.0f}", "/100", "🔥")
    with c4:
        most_common = df["stress_level"].mode()[0]
        metric_card("Most Common Level", most_common, "", "🧠")

    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        section_header("Stress Level Distribution", "")
        counts = df["stress_level"].value_counts()
        fig = px.pie(values=counts.values, names=counts.index, hole=0.5,
                     color=counts.index,
                     color_discrete_map={"Low": "#10B981", "Moderate": "#F59E0B", "High": "#EF4444", "Severe": "#DC2626"})
        fig.update_layout(template="plotly_dark", height=340, paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        section_header("Score Trends Over Time", "")
        fig = go.Figure()
        for col, color in [("wellness_score", "#10B981"), ("burnout_risk", "#EF4444"),
                            ("productivity_score", "#6366F1"), ("health_score", "#06B6D4")]:
            fig.add_trace(go.Scatter(x=df["date"], y=df[col], mode="lines+markers", name=col.replace("_", " ").title(),
                                      line=dict(width=2.5, color=color)))
        fig.update_layout(template="plotly_dark", height=340, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                           legend=dict(orientation="h", yanchor="bottom", y=1.02))
        st.plotly_chart(fig, use_container_width=True)

    section_header("Lifestyle Correlation Matrix", "How your logged habits relate to each other")
    numeric_cols = ["wellness_score", "burnout_risk", "sleep_hours", "study_hours", "screen_time",
                     "exercise_hours", "cgpa", "attendance", "academic_pressure", "financial_stress"]
    numeric_cols = [c for c in numeric_cols if c in df.columns]
    if len(df) >= 3 and len(numeric_cols) >= 2:
        corr = df[numeric_cols].corr()
        fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", aspect="auto", zmin=-1, zmax=1)
        fig.update_layout(template="plotly_dark", height=420, paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.caption("Log a few more assessments to unlock the correlation matrix.")

    section_header("CGPA vs Stress", "")
    if "cgpa" in df.columns:
        fig = px.scatter(df, x="cgpa", y="wellness_score", color="stress_level", size="burnout_risk",
                          color_discrete_map={"Low": "#10B981", "Moderate": "#F59E0B", "High": "#EF4444", "Severe": "#DC2626"})
        fig.update_layout(template="plotly_dark", height=380, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)


def _render_model_comparison() -> None:
    section_header("Model Leaderboard", "All 5 classifiers trained on the platform's dataset and compared head-to-head")

    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🔁 Retrain All Models", use_container_width=True):
            with st.spinner("Retraining Random Forest, XGBoost, LightGBM, CatBoost, Gradient Boosting..."):
                metadata = train_all_models()
            st.session_state["model_metadata"] = metadata
            st.success(f"Retrained. Best model: {metadata['best_model_name']}")

    metadata = st.session_state.get("model_metadata") or ensure_model_trained()
    results = metadata["results"]
    df = pd.DataFrame(results)[["name", "accuracy", "precision", "recall", "f1", "cv_mean_accuracy"]]
    df.columns = ["Model", "Accuracy", "Precision", "Recall", "F1 Score", "CV Accuracy"]
    for col in df.columns[1:]:
        df[col] = (df[col] * 100).round(2)

    best_name = metadata["best_model_name"]
    st.markdown(f"🏆 **Best performing model: `{best_name}`** (auto-selected and deployed for live predictions)")

    st.dataframe(
        df.style.background_gradient(subset=["Accuracy", "Precision", "Recall", "F1 Score"], cmap="Greens"),
        use_container_width=True, hide_index=True,
    )

    fig = go.Figure()
    for metric in ["Accuracy", "Precision", "Recall", "F1 Score"]:
        fig.add_trace(go.Bar(name=metric, x=df["Model"], y=df[metric]))
    fig.update_layout(barmode="group", template="plotly_dark", height=400, paper_bgcolor="rgba(0,0,0,0)",
                       plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", yanchor="bottom", y=1.02))
    st.plotly_chart(fig, use_container_width=True)

    section_header("Confusion Matrix — Best Model", "")
    best_result = next(r for r in results if r["name"] == best_name)
    labels = metadata["labels"]
    fig = px.imshow(best_result["confusion"], text_auto=True, x=labels, y=labels,
                     color_continuous_scale="Purples", labels=dict(x="Predicted", y="Actual"))
    fig.update_layout(template="plotly_dark", height=380, paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)
