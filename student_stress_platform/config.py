"""
config.py
---------
Central configuration for the AI Powered Student Lifestyle & Stress
Prediction Platform. All paths, constants, and environment-driven
settings live here so the rest of the codebase never hardcodes them.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
MODELS_DIR = BASE_DIR / "models"
DATABASE_DIR = BASE_DIR / "database"
REPORTS_DIR = BASE_DIR / "reports"
EXPORTS_DIR = BASE_DIR / "exports"
LOGS_DIR = BASE_DIR / "logs"

for _dir in (ASSETS_DIR, MODELS_DIR, DATABASE_DIR, REPORTS_DIR, EXPORTS_DIR, LOGS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Environment variables
# ---------------------------------------------------------------------------
load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
APP_SECRET_KEY = os.getenv("APP_SECRET_KEY", "dev-secret-change-me")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATABASE_DIR / 'app_data.db'}")

DEFAULT_ADMIN_EMAIL = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@example.com")
DEFAULT_ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD", "Admin@123")

# ---------------------------------------------------------------------------
# App metadata
# ---------------------------------------------------------------------------
APP_NAME = "MindMetrics AI"
APP_TAGLINE = "AI-Powered Student Lifestyle & Stress Intelligence Platform"
APP_VERSION = "1.0.0"

# ---------------------------------------------------------------------------
# ML constants
# ---------------------------------------------------------------------------
MODEL_PATH = MODELS_DIR / "stress_model.joblib"
MODEL_METADATA_PATH = MODELS_DIR / "model_metadata.joblib"
SCALER_PATH = MODELS_DIR / "scaler.joblib"
ENCODER_PATH = MODELS_DIR / "encoders.joblib"

RANDOM_STATE = 42
SYNTHETIC_SAMPLE_SIZE = 4000

STRESS_LABELS = ["Low", "Moderate", "High", "Severe"]

DEPARTMENTS = [
    "Computer Science", "Electronics", "Mechanical", "Civil",
    "Electrical", "Business Administration", "Biotechnology", "Design",
]

DIET_QUALITY_OPTIONS = ["Poor", "Average", "Good", "Excellent"]
FAMILY_SUPPORT_OPTIONS = ["Low", "Moderate", "High"]
PERSONALITY_TYPES = ["Introvert", "Extrovert", "Ambivert"]
MOOD_OPTIONS = ["Very Low", "Low", "Neutral", "Good", "Excellent"]
RELATIONSHIP_STATUS_OPTIONS = ["Single", "In a relationship", "It's complicated"]

# Feature columns used by the ML pipeline, in a fixed order.
NUMERIC_FEATURES = [
    "age", "cgpa", "attendance", "study_hours", "sleep_hours",
    "screen_time", "exercise_hours", "meditation_minutes", "water_intake_liters",
    "social_media_hours", "gaming_hours", "financial_stress", "academic_pressure",
    "assignments_per_week", "exam_frequency", "internet_usage_hours",
    "previous_stress_history",
]

CATEGORICAL_FEATURES = [
    "gender", "department", "semester", "diet_quality", "family_support",
    "relationship_status", "part_time_job", "personality_type", "mood",
]

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
