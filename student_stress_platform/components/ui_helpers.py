"""
components/ui_helpers.py
--------------------------
Reusable UI building blocks for a premium SaaS look: global CSS injection
(glassmorphism, gradients, animations), metric cards, risk badges, and a
consistent color system shared across every page.
"""

from __future__ import annotations

import streamlit as st

# ---------------------------------------------------------------------------
# Color system
# ---------------------------------------------------------------------------
COLORS = {
    "primary": "#4338CA",
    "primary_light": "#6366F1",
    "accent": "#06B6D4",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "severe": "#DC2626",
    "bg_dark": "#0F172A",
    "bg_light": "#F8FAFC",
}

RISK_COLORS = {
    "Low": "#10B981",
    "Moderate": "#F59E0B",
    "High": "#EF4444",
    "Severe": "#DC2626",
}


def inject_global_css(dark_mode: bool = False) -> None:
    """Inject the platform's global stylesheet: gradients, glass cards,
    animated transitions, and typography, adapted for light/dark mode."""
    bg = "#0B1120" if dark_mode else "#F5F7FB"
    card_bg = "rgba(30, 41, 59, 0.55)" if dark_mode else "rgba(255, 255, 255, 0.75)"
    text_color = "#E2E8F0" if dark_mode else "#1E293B"
    border_color = "rgba(148, 163, 184, 0.18)" if dark_mode else "rgba(15, 23, 42, 0.06)"

    st.markdown(f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}

        .stApp {{
            background: {bg};
            background-image:
                radial-gradient(at 0% 0%, rgba(99, 102, 241, 0.12) 0px, transparent 50%),
                radial-gradient(at 100% 0%, rgba(6, 182, 212, 0.10) 0px, transparent 50%);
            color: {text_color};
        }}

        #MainMenu {{visibility: hidden;}}
        footer {{visibility: hidden;}}
        header {{visibility: hidden;}}

        .glass-card {{
            background: {card_bg};
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid {border_color};
            border-radius: 18px;
            padding: 1.4rem 1.6rem;
            box-shadow: 0 8px 32px rgba(15, 23, 42, 0.08);
            transition: transform 0.25s ease, box-shadow 0.25s ease;
            animation: fadeInUp 0.5s ease;
        }}
        .glass-card:hover {{
            transform: translateY(-3px);
            box-shadow: 0 16px 40px rgba(67, 56, 202, 0.18);
        }}

        .metric-value {{
            font-size: 2.1rem;
            font-weight: 800;
            background: linear-gradient(135deg, #4338CA, #06B6D4);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
        }}
        .metric-label {{
            font-size: 0.82rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: {'#94A3B8' if dark_mode else '#64748B'};
            margin-bottom: 0.3rem;
        }}
        .metric-delta {{
            font-size: 0.78rem;
            font-weight: 600;
        }}

        .badge {{
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.02em;
        }}

        .hero-title {{
            font-size: 2.4rem;
            font-weight: 800;
            background: linear-gradient(135deg, #4338CA, #6366F1 45%, #06B6D4);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.2rem;
        }}
        .hero-subtitle {{
            color: {'#94A3B8' if dark_mode else '#64748B'};
            font-size: 1.02rem;
            margin-bottom: 1.6rem;
        }}

        .stButton>button {{
            border-radius: 12px;
            font-weight: 600;
            border: none;
            background: linear-gradient(135deg, #4338CA, #6366F1);
            color: white;
            padding: 0.55rem 1.4rem;
            transition: all 0.2s ease;
        }}
        .stButton>button:hover {{
            transform: translateY(-2px);
            box-shadow: 0 10px 24px rgba(67, 56, 202, 0.35);
        }}

        section[data-testid="stSidebar"] {{
            background: {'rgba(15, 23, 42, 0.85)' if dark_mode else 'rgba(255,255,255,0.85)'};
            backdrop-filter: blur(20px);
            border-right: 1px solid {border_color};
        }}

        @keyframes fadeInUp {{
            from {{ opacity: 0; transform: translateY(12px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        div[data-testid="stMetric"] {{
            background: {card_bg};
            border: 1px solid {border_color};
            border-radius: 16px;
            padding: 1rem;
        }}
    </style>
    """, unsafe_allow_html=True)


def metric_card(label: str, value: str, sublabel: str = "", icon: str = "") -> None:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">{icon} {label}</div>
        <p class="metric-value">{value}</p>
        <div class="metric-delta">{sublabel}</div>
    </div>
    """, unsafe_allow_html=True)


def risk_badge(level: str) -> str:
    color = RISK_COLORS.get(level, "#6B7280")
    return f'<span class="badge" style="background:{color}22;color:{color};border:1px solid {color}55;">{level}</span>'


def section_header(title: str, subtitle: str = "") -> None:
    st.markdown(f"""
    <div style="margin-bottom: 1.2rem;">
        <div class="hero-title" style="font-size:1.6rem;">{title}</div>
        <div class="hero-subtitle" style="margin-bottom:0.4rem;">{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)


def hero_header(title: str, subtitle: str) -> None:
    st.markdown(f"""
    <div class="hero-title">{title}</div>
    <div class="hero-subtitle">{subtitle}</div>
    """, unsafe_allow_html=True)
