"""
utils/gemini_assistant.py
---------------------------
Wraps the Google Gemini API for the in-app AI assistant: free-form chat plus
structured personalized recommendations (diet, sleep, study plan, workout,
exam strategy, motivational messages).

If GEMINI_API_KEY is not configured, every function degrades gracefully and
returns a clear, honest message instead of crashing or silently faking a
response -- the app should never pretend an LLM call happened when it didn't.
"""

from __future__ import annotations

import logging
from typing import Optional

from config import GEMINI_API_KEY

logger = logging.getLogger(__name__)

_MODEL_NAME = "gemini-2.0-flash"

_SYSTEM_PROMPT = """You are MindMetrics AI, a supportive, knowledgeable wellness assistant \
embedded in a student lifestyle and stress-management platform. You give practical, \
encouraging, and specific advice about study habits, sleep, stress management, diet, \
exercise, and time management for college students. Keep responses concise (under 200 \
words unless asked for detail), warm but not saccharine, and always practical. \
You are not a substitute for a licensed therapist or doctor -- if a student describes \
severe distress, self-harm, or crisis-level symptoms, gently and clearly encourage them \
to reach out to a counselor, campus mental health service, or a crisis helpline in \
addition to anything else you say."""


def _get_client():
    """Lazily import + configure the Gemini SDK. Returns None if unavailable."""
    if not GEMINI_API_KEY:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        return genai.GenerativeModel(_MODEL_NAME, system_instruction=_SYSTEM_PROMPT)
    except Exception:  # noqa: BLE001
        logger.exception("Failed to initialize Gemini client")
        return None


def is_configured() -> bool:
    return bool(GEMINI_API_KEY)


def chat(message: str, history: Optional[list[dict]] = None) -> str:
    """Send a chat message with optional prior turns. history items look like
    {"role": "user"|"model", "content": "..."}"""
    model = _get_client()
    if model is None:
        return (
            "The AI assistant isn't connected yet. Add a `GEMINI_API_KEY` to your `.env` "
            "file (see `.env.example`) to enable live chat, personalized tips, and "
            "AI-generated recommendations."
        )
    try:
        convo = model.start_chat(history=[
            {"role": h["role"], "parts": [h["content"]]} for h in (history or [])
        ])
        response = convo.send_message(message)
        return response.text.strip()
    except Exception as exc:  # noqa: BLE001
        logger.exception("Gemini chat call failed")
        return f"Sorry, I couldn't reach the AI service right now ({exc}). Please try again shortly."


def generate_recommendations(prediction_summary: dict, student_profile: dict) -> str:
    """Generate a personalized recommendation block from a prediction result."""
    model = _get_client()
    if model is None:
        return (
            "AI-generated personalized recommendations require a `GEMINI_API_KEY`. "
            "In the meantime, here are general tips: aim for 7-8 hours of sleep, "
            "take short breaks every 45-60 minutes of study, and reach out to a "
            "trusted friend, family member, or counselor if stress feels overwhelming."
        )

    prompt = f"""A student has the following predicted wellness profile:
- Stress level: {prediction_summary.get('stress_level')}
- Burnout risk: {prediction_summary.get('burnout_risk')}/100
- Wellness score: {prediction_summary.get('wellness_score')}/100
- Sleep quality: {prediction_summary.get('sleep_quality')}/100
- Productivity score: {prediction_summary.get('productivity_score')}/100

Relevant profile details: sleep {student_profile.get('sleep_hours')}h/night, \
study {student_profile.get('study_hours')}h/day, exercise {student_profile.get('exercise_hours')}h/day, \
diet quality: {student_profile.get('diet_quality')}, academic pressure: {student_profile.get('academic_pressure')}/10.

Write a short, structured set of personalized recommendations covering: \
(1) stress reduction tips, (2) sleep advice, (3) a simple study schedule suggestion, \
(4) a light workout suggestion, and (5) one motivational closing line. Use short \
headers and bullet points. Keep the whole thing under 220 words."""

    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as exc:  # noqa: BLE001
        logger.exception("Gemini recommendation call failed")
        return f"Sorry, I couldn't generate AI recommendations right now ({exc})."


def generate_weekly_report(recent_predictions: list[dict]) -> str:
    """Summarize a student's recent prediction history into a short narrative report."""
    model = _get_client()
    if model is None:
        return "AI-generated weekly summaries require a `GEMINI_API_KEY` to be configured."
    if not recent_predictions:
        return "Not enough prediction history yet to generate a weekly report."

    trend_text = "\n".join(
        f"- {p['created_at']}: stress={p['stress_level']}, wellness={p['wellness_score']}, "
        f"burnout={p['burnout_risk']}"
        for p in recent_predictions
    )
    prompt = f"""Here is a student's recent prediction history:
{trend_text}

Write a short, encouraging weekly wellness summary (under 150 words) that notes the \
trend direction (improving, stable, or worsening), highlights one positive, and gives \
one concrete suggestion for the coming week."""

    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as exc:  # noqa: BLE001
        logger.exception("Gemini weekly report call failed")
        return f"Sorry, I couldn't generate the weekly report right now ({exc})."
