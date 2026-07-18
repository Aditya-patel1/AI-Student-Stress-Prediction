"""
utils/report_generator.py
---------------------------
Builds a professional multi-section PDF wellness report using ReportLab:
cover summary, prediction results table, embedded charts (passed in as
PNG bytes from Plotly/Matplotlib), risk explanation, and AI recommendations.
"""

from __future__ import annotations

import datetime as dt
import io
import logging
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, HRFlowable
)

from config import REPORTS_DIR, APP_NAME

logger = logging.getLogger(__name__)


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="TitleBrand", fontSize=22, leading=26, textColor=colors.HexColor("#4338CA"),
        spaceAfter=6, fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="SubTitle", fontSize=11, textColor=colors.HexColor("#6B7280"), spaceAfter=16,
    ))
    styles.add(ParagraphStyle(
        name="SectionHeader", fontSize=14, textColor=colors.HexColor("#1F2937"),
        spaceBefore=14, spaceAfter=8, fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="BodyTextCustom", fontSize=10, leading=15, textColor=colors.HexColor("#374151"),
    ))
    return styles


def generate_pdf_report(
    student_name: str,
    prediction: dict,
    chart_images: dict[str, bytes] | None = None,
    ai_recommendations: str | None = None,
    filename: str | None = None,
) -> Path:
    """
    Build a PDF report and return the file path.

    chart_images: dict of {title: png_bytes} to embed, e.g. from a Plotly
    figure via fig.to_image(format="png").
    """
    filename = filename or f"wellness_report_{student_name.replace(' ', '_')}_{dt.date.today()}.pdf"
    out_path = REPORTS_DIR / filename

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        topMargin=2 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
    )
    styles = _styles()
    story = []

    # --- Cover / header ---
    story.append(Paragraph(f"{APP_NAME}", styles["TitleBrand"]))
    story.append(Paragraph("AI-Powered Student Wellness &amp; Stress Report", styles["SubTitle"]))
    story.append(HRFlowable(width="100%", color=colors.HexColor("#E5E7EB"), thickness=1))
    story.append(Spacer(1, 12))

    meta_table = Table([
        ["Student", student_name],
        ["Report generated", dt.datetime.now().strftime("%d %B %Y, %I:%M %p")],
        ["Model used", prediction.get("model_used", "N/A")],
    ], colWidths=[4 * cm, 10 * cm])
    meta_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#6B7280")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 16))

    # --- Prediction summary ---
    story.append(Paragraph("Prediction Summary", styles["SectionHeader"]))
    summary_rows = [["Metric", "Score"]]
    metric_map = {
        "Stress Level": prediction.get("stress_level"),
        "Confidence": f"{prediction.get('confidence')}%",
        "Burnout Risk": f"{prediction.get('burnout_risk')}/100",
        "Wellness Score": f"{prediction.get('wellness_score')}/100",
        "Productivity Score": f"{prediction.get('productivity_score')}/100",
        "Lifestyle Score": f"{prediction.get('lifestyle_score')}/100",
        "Health Score": f"{prediction.get('health_score')}/100",
        "Depression Risk": f"{prediction.get('depression_risk')}/100",
        "Anxiety Risk": f"{prediction.get('anxiety_risk')}/100",
        "Sleep Quality": f"{prediction.get('sleep_quality')}/100",
    }
    for k, v in metric_map.items():
        summary_rows.append([k, str(v)])

    tbl = Table(summary_rows, colWidths=[7 * cm, 7 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4338CA")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 16))

    # --- Charts ---
    if chart_images:
        story.append(Paragraph("Visual Analytics", styles["SectionHeader"]))
        for title, png_bytes in chart_images.items():
            story.append(Paragraph(title, styles["BodyTextCustom"]))
            try:
                img = Image(io.BytesIO(png_bytes), width=15 * cm, height=8 * cm)
                story.append(img)
                story.append(Spacer(1, 10))
            except Exception:  # noqa: BLE001
                logger.exception("Failed to embed chart '%s'", title)

    # --- AI recommendations ---
    if ai_recommendations:
        story.append(PageBreak())
        story.append(Paragraph("AI-Generated Recommendations", styles["SectionHeader"]))
        for para in ai_recommendations.split("\n"):
            if para.strip():
                story.append(Paragraph(para.strip(), styles["BodyTextCustom"]))
                story.append(Spacer(1, 4))

    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", color=colors.HexColor("#E5E7EB"), thickness=1))
    story.append(Paragraph(
        "This report is generated by an AI system for informational and self-awareness "
        "purposes only. It is not a clinical diagnosis. If you are experiencing severe "
        "distress, please contact a licensed counselor or mental health professional.",
        styles["SubTitle"],
    ))

    doc.build(story)
    logger.info("PDF report generated at %s", out_path)
    return out_path
