"""
pages/reports_page.py
------------------------
Export center: generate a polished PDF wellness report (with embedded
charts and optional AI recommendations), or export raw prediction history
as CSV / Excel.
"""

from __future__ import annotations

import io
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui_helpers import hero_header, section_header
from database.db import Prediction, get_session
from utils import gemini_assistant as gemini
from utils.report_generator import generate_pdf_report
from utils.session import current_user


def render_reports_page() -> None:
    hero_header("📄 Reports & Export", "Download a professional PDF report or export your raw data")

    prediction = st.session_state.get("last_prediction")
    user = current_user()

    tab_pdf, tab_data = st.tabs(["📑 PDF Wellness Report", "📊 Export Data (CSV / Excel)"])

    with tab_pdf:
        if not prediction:
            st.info("Run a prediction on the **AI Prediction** page first to generate a report.")
        else:
            _render_pdf_tab(prediction, user)

    with tab_data:
        _render_data_export_tab(user)


def _render_pdf_tab(prediction: dict, user: dict) -> None:
    section_header("Report Options", "")
    include_ai = st.checkbox("Include AI-generated recommendations", value=gemini.is_configured())
    include_charts = st.checkbox("Include visual charts", value=True)

    if st.button("📄 Generate PDF Report", use_container_width=True):
        with st.spinner("Building your report..."):
            chart_images = {}
            if include_charts:
                chart_images["Wellness Overview"] = _score_bar_chart_png(prediction)

            ai_text = None
            if include_ai:
                student_input = st.session_state.get("last_prediction_input", {})
                ai_text = gemini.generate_recommendations(prediction, student_input)

            path = generate_pdf_report(
                student_name=user["full_name"],
                prediction=prediction,
                chart_images=chart_images or None,
                ai_recommendations=ai_text,
            )

        with open(path, "rb") as f:
            st.success("Report generated successfully!")
            st.download_button(
                "⬇️ Download PDF Report", data=f.read(),
                file_name=path.name, mime="application/pdf", use_container_width=True,
            )


def _score_bar_chart_png(prediction: dict) -> bytes:
    metrics = {
        "Burnout Risk": prediction["burnout_risk"],
        "Wellness": prediction["wellness_score"],
        "Productivity": prediction["productivity_score"],
        "Lifestyle": prediction["lifestyle_score"],
        "Health": prediction["health_score"],
    }
    fig = go.Figure(go.Bar(x=list(metrics.keys()), y=list(metrics.values()),
                            marker_color=["#EF4444", "#10B981", "#6366F1", "#22D3EE", "#F59E0B"]))
    fig.update_layout(template="plotly_white", height=420, width=800, margin=dict(l=20, r=20, t=20, b=20))
    try:
        return fig.to_image(format="png", engine="kaleido")
    except Exception:
        # kaleido may not be installed; degrade gracefully with no chart image
        return b""


def _render_data_export_tab(user: dict) -> None:
    session = get_session()
    try:
        records = (
            session.query(Prediction)
            .filter(Prediction.user_id == user["id"])
            .order_by(Prediction.created_at.desc())
            .all()
        )
    finally:
        session.close()

    if not records:
        st.info("No prediction history to export yet.")
        return

    rows = []
    for r in records:
        row = {
            "date": r.created_at, "stress_level": r.stress_level, "confidence": r.stress_probability,
            "burnout_risk": r.burnout_risk, "wellness_score": r.wellness_score,
            "productivity_score": r.productivity_score, "lifestyle_score": r.lifestyle_score,
            "health_score": r.health_score, "model_used": r.model_used,
        }
        row.update(json.loads(r.input_json))
        rows.append(row)

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Download CSV", data=csv_bytes, file_name="prediction_history.csv",
                            mime="text/csv", use_container_width=True)
    with c2:
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Predictions")
        st.download_button("⬇️ Download Excel", data=buffer.getvalue(), file_name="prediction_history.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True)
