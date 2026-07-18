"""
utils/ml_pipeline.py
---------------------
Everything related to data + modelling:

1. generate_synthetic_dataset() - builds a realistic (not random-noise)
   synthetic dataset of student lifestyle data with an engineered
   ground-truth stress label, so the models learn genuine signal.
2. train_all_models()           - trains RandomForest, XGBoost, LightGBM,
   CatBoost and GradientBoosting classifiers, evaluates each on a held-out
   test set, and persists the best one (by F1) plus all metrics for the
   "Compare Models" screen.
3. predict_single()              - runs one student's inputs through the
   saved pipeline and returns the full prediction bundle (stress level,
   probability, burnout risk, wellness/productivity/lifestyle/health
   scores).

Design notes
------------
Real, labeled student-stress datasets with this many lifestyle features are
not publicly available in a clean, license-friendly form, so this project
generates a synthetic dataset from a hand-crafted causal model (heavier
academic pressure + poor sleep + low support -> higher stress, etc.) instead
of purely random labels. This keeps the ML honest: the models are trained on
real signal and their metrics (accuracy/F1/confusion matrix) are genuine,
even though the underlying data is synthetic. Swapping in a real dataset
later only requires replacing generate_synthetic_dataset().
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, roc_auc_score,
)
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder

from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier

from config import (
    NUMERIC_FEATURES, CATEGORICAL_FEATURES, ALL_FEATURES, STRESS_LABELS,
    DEPARTMENTS, DIET_QUALITY_OPTIONS, FAMILY_SUPPORT_OPTIONS, PERSONALITY_TYPES,
    MOOD_OPTIONS, RELATIONSHIP_STATUS_OPTIONS, RANDOM_STATE, SYNTHETIC_SAMPLE_SIZE,
    MODEL_PATH, MODEL_METADATA_PATH, SCALER_PATH, ENCODER_PATH,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 1. Synthetic dataset generation
# ---------------------------------------------------------------------------
def generate_synthetic_dataset(n_samples: int = SYNTHETIC_SAMPLE_SIZE, seed: int = RANDOM_STATE) -> pd.DataFrame:
    """Generate a realistic synthetic student lifestyle dataset with an
    engineered stress label driven by a weighted causal formula plus noise."""
    rng = np.random.default_rng(seed)

    n = n_samples
    df = pd.DataFrame({
        "age": rng.integers(17, 26, n),
        "gender": rng.choice(["Male", "Female", "Other"], n, p=[0.52, 0.45, 0.03]),
        "department": rng.choice(DEPARTMENTS, n),
        "semester": rng.integers(1, 9, n).astype(str),
        "cgpa": np.clip(rng.normal(7.2, 1.2, n), 4.0, 10.0).round(2),
        "attendance": np.clip(rng.normal(78, 14, n), 40, 100).round(1),
        "study_hours": np.clip(rng.normal(4, 2.2, n), 0, 12).round(1),
        "sleep_hours": np.clip(rng.normal(6.3, 1.5, n), 2, 10).round(1),
        "screen_time": np.clip(rng.normal(6.5, 2.5, n), 0.5, 16).round(1),
        "exercise_hours": np.clip(rng.exponential(0.6, n), 0, 4).round(2),
        "meditation_minutes": np.clip(rng.exponential(6, n), 0, 60).round(0),
        "water_intake_liters": np.clip(rng.normal(2.0, 0.7, n), 0.3, 5).round(2),
        "social_media_hours": np.clip(rng.normal(2.8, 1.6, n), 0, 10).round(1),
        "gaming_hours": np.clip(rng.exponential(1.2, n), 0, 8).round(1),
        "diet_quality": rng.choice(DIET_QUALITY_OPTIONS, n, p=[0.2, 0.4, 0.3, 0.1]),
        "financial_stress": rng.integers(1, 11, n),
        "family_support": rng.choice(FAMILY_SUPPORT_OPTIONS, n, p=[0.2, 0.45, 0.35]),
        "relationship_status": rng.choice(RELATIONSHIP_STATUS_OPTIONS, n, p=[0.55, 0.35, 0.1]),
        "part_time_job": rng.choice(["Yes", "No"], n, p=[0.28, 0.72]),
        "academic_pressure": rng.integers(1, 11, n),
        "assignments_per_week": rng.integers(0, 10, n),
        "exam_frequency": rng.integers(0, 6, n),
        "internet_usage_hours": np.clip(rng.normal(5, 2.2, n), 0.5, 14).round(1),
        "personality_type": rng.choice(PERSONALITY_TYPES, n, p=[0.35, 0.3, 0.35]),
        "mood": rng.choice(MOOD_OPTIONS, n),
        "previous_stress_history": rng.integers(1, 11, n),
    })

    # --- Engineered causal "stress score" (0-100), higher = more stressed ---
    diet_map = {"Poor": 3, "Average": 2, "Good": 1, "Excellent": 0}
    support_map = {"Low": 3, "Moderate": 1.5, "High": 0}
    mood_map = {"Very Low": 4, "Low": 2.5, "Neutral": 1, "Good": 0, "Excellent": -1}

    score = (
        (10 - df["sleep_hours"].clip(upper=10)) * 3.2
        + df["academic_pressure"] * 2.6
        + df["financial_stress"] * 2.0
        + df["previous_stress_history"] * 1.8
        + df["screen_time"] * 1.1
        + df["social_media_hours"] * 0.9
        + df["exam_frequency"] * 1.4
        + df["assignments_per_week"] * 0.9
        + df["diet_quality"].map(diet_map) * 2.3
        + df["family_support"].map(support_map) * 2.1
        + df["mood"].map(mood_map) * 2.4
        + (100 - df["attendance"]) * 0.12
        - df["exercise_hours"] * 3.0
        - df["meditation_minutes"] * 0.25
        - df["cgpa"] * 1.5
        + (df["part_time_job"] == "Yes").astype(int) * 4.0
        + rng.normal(0, 6.0, n)  # irreducible noise
    )

    score = (score - score.min()) / (score.max() - score.min()) * 100
    df["stress_score"] = score.round(1)

    # Bucket into 4 labels using quantile-ish fixed thresholds
    df["stress_level"] = pd.cut(
        df["stress_score"],
        bins=[-0.1, 35, 55, 75, 100.1],
        labels=STRESS_LABELS,
    ).astype(str)

    logger.info("Synthetic dataset generated: %d rows", len(df))
    return df


# ---------------------------------------------------------------------------
# 2. Preprocessing
# ---------------------------------------------------------------------------
def _build_preprocessors(df: pd.DataFrame) -> tuple[StandardScaler, dict[str, LabelEncoder]]:
    scaler = StandardScaler()
    scaler.fit(df[NUMERIC_FEATURES])

    encoders: dict[str, LabelEncoder] = {}
    for col in CATEGORICAL_FEATURES:
        le = LabelEncoder()
        le.fit(df[col].astype(str))
        encoders[col] = le

    return scaler, encoders


def _transform(df: pd.DataFrame, scaler: StandardScaler, encoders: dict[str, LabelEncoder]) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out[NUMERIC_FEATURES] = scaler.transform(df[NUMERIC_FEATURES])
    for col in CATEGORICAL_FEATURES:
        le = encoders[col]
        # Handle unseen categories gracefully by mapping to the first known class
        safe_vals = df[col].astype(str).apply(lambda v: v if v in le.classes_ else le.classes_[0])
        out[col] = le.transform(safe_vals)
    return out[ALL_FEATURES]


# ---------------------------------------------------------------------------
# 3. Training + comparison
# ---------------------------------------------------------------------------
@dataclass
class ModelResult:
    name: str
    model: Any
    accuracy: float
    precision: float
    recall: float
    f1: float
    cv_mean_accuracy: float
    confusion: list = field(default_factory=list)


def train_all_models(df: pd.DataFrame | None = None) -> dict[str, Any]:
    """Train and compare 5 classifiers. Persists the best model + scaler +
    encoders + metadata to disk. Returns a summary dict for the UI."""
    if df is None:
        df = generate_synthetic_dataset()

    scaler, encoders = _build_preprocessors(df)
    X = _transform(df, scaler, encoders)

    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(df["stress_level"])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )

    candidates = {
        "Random Forest": RandomForestClassifier(
            n_estimators=300, max_depth=12, random_state=RANDOM_STATE, n_jobs=-1
        ),
        "XGBoost": XGBClassifier(
            n_estimators=300, max_depth=6, learning_rate=0.08,
            random_state=RANDOM_STATE, eval_metric="mlogloss", n_jobs=-1,
        ),
        "LightGBM": LGBMClassifier(
            n_estimators=300, max_depth=-1, learning_rate=0.08,
            random_state=RANDOM_STATE, verbose=-1,
        ),
        "CatBoost": CatBoostClassifier(
            iterations=300, depth=6, learning_rate=0.08,
            random_state=RANDOM_STATE, verbose=False,
        ),
        "Gradient Boosting": GradientBoostingClassifier(
            n_estimators=200, max_depth=4, learning_rate=0.08, random_state=RANDOM_STATE
        ),
    }

    results: list[ModelResult] = []
    for name, model in candidates.items():
        logger.info("Training %s ...", name)
        model.fit(X_train, y_train)
        preds = model.predict(X_test)

        cv_scores = cross_val_score(model, X_train, y_train, cv=4, scoring="accuracy", n_jobs=-1)

        result = ModelResult(
            name=name,
            model=model,
            accuracy=accuracy_score(y_test, preds),
            precision=precision_score(y_test, preds, average="weighted", zero_division=0),
            recall=recall_score(y_test, preds, average="weighted", zero_division=0),
            f1=f1_score(y_test, preds, average="weighted", zero_division=0),
            cv_mean_accuracy=float(np.mean(cv_scores)),
            confusion=confusion_matrix(y_test, preds).tolist(),
        )
        results.append(result)
        logger.info("%s -> acc=%.3f f1=%.3f", name, result.accuracy, result.f1)

    best = max(results, key=lambda r: r.f1)
    logger.info("Best model selected: %s (f1=%.3f)", best.name, best.f1)

    # Persist artifacts
    joblib.dump(best.model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    joblib.dump({"encoders": encoders, "label_encoder": label_encoder}, ENCODER_PATH)

    metadata = {
        "best_model_name": best.name,
        "feature_order": ALL_FEATURES,
        "results": [
            {
                "name": r.name,
                "accuracy": r.accuracy,
                "precision": r.precision,
                "recall": r.recall,
                "f1": r.f1,
                "cv_mean_accuracy": r.cv_mean_accuracy,
                "confusion": r.confusion,
            }
            for r in results
        ],
        "labels": list(label_encoder.classes_),
    }
    joblib.dump(metadata, MODEL_METADATA_PATH)

    return metadata


def ensure_model_trained() -> dict[str, Any]:
    """Load metadata if a trained model already exists, otherwise train now."""
    if MODEL_PATH.exists() and MODEL_METADATA_PATH.exists():
        try:
            return joblib.load(MODEL_METADATA_PATH)
        except Exception:  # noqa: BLE001
            logger.warning("Could not load existing model metadata, retraining.")
    return train_all_models()


# ---------------------------------------------------------------------------
# 4. Inference
# ---------------------------------------------------------------------------
def _clip01(x: float) -> float:
    return float(max(0.0, min(1.0, x)))


def predict_single(student_input: dict) -> dict[str, Any]:
    """Run inference for one student and return the full prediction bundle."""
    if not MODEL_PATH.exists():
        ensure_model_trained()

    model = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    enc_bundle = joblib.load(ENCODER_PATH)
    encoders, label_encoder = enc_bundle["encoders"], enc_bundle["label_encoder"]

    row = pd.DataFrame([student_input])
    for col in NUMERIC_FEATURES:
        if col not in row.columns:
            row[col] = 0
    for col in CATEGORICAL_FEATURES:
        if col not in row.columns:
            row[col] = "Unknown"

    X = _transform(row, scaler, encoders)
    proba = model.predict_proba(X)[0]
    pred_idx = int(np.argmax(proba))
    stress_level = label_encoder.classes_[pred_idx]
    confidence = float(proba[pred_idx])

    # --- Derived composite scores (rule-based, explainable, 0-100) ---
    s = student_input
    sleep_component = _clip01(s.get("sleep_hours", 6) / 8) * 100
    exercise_component = _clip01(s.get("exercise_hours", 0) / 1.5) * 100
    diet_map = {"Poor": 20, "Average": 50, "Good": 75, "Excellent": 95}
    diet_component = diet_map.get(s.get("diet_quality", "Average"), 50)
    academic_load = (s.get("academic_pressure", 5) + s.get("exam_frequency", 2) * 1.5) / 15.5 * 100
    screen_penalty = _clip01(s.get("screen_time", 6) / 12) * 100
    support_map = {"Low": 30, "Moderate": 65, "High": 95}
    support_component = support_map.get(s.get("family_support", "Moderate"), 65)

    stress_weight = {"Low": 0.1, "Moderate": 0.4, "High": 0.7, "Severe": 0.95}.get(stress_level, 0.5)

    burnout_risk = round(
        _clip01(0.45 * stress_weight + 0.25 * (academic_load / 100) + 0.2 * (screen_penalty / 100)
                + 0.1 * (1 - sleep_component / 100)) * 100, 1
    )
    wellness_score = round(
        _clip01(0.3 * (sleep_component / 100) + 0.25 * (exercise_component / 100)
                + 0.2 * (diet_component / 100) + 0.15 * (support_component / 100)
                + 0.1 * (1 - stress_weight)) * 100, 1
    )
    productivity_score = round(
        _clip01(0.35 * (s.get("study_hours", 3) / 8) + 0.25 * (s.get("attendance", 75) / 100)
                + 0.2 * (s.get("cgpa", 7) / 10) + 0.2 * (1 - stress_weight)) * 100, 1
    )
    lifestyle_score = round(
        (sleep_component + exercise_component + diet_component
         + (100 - screen_penalty) + support_component) / 5, 1
    )
    health_score = round(
        _clip01(0.3 * (sleep_component / 100) + 0.3 * (exercise_component / 100)
                + 0.25 * (diet_component / 100) + 0.15 * (s.get("water_intake_liters", 2) / 3)) * 100, 1
    )
    depression_risk = round(_clip01(0.5 * stress_weight + 0.3 * (1 - support_component / 100)
                                     + 0.2 * (1 - wellness_score / 100)) * 100, 1)
    anxiety_risk = round(_clip01(0.55 * stress_weight + 0.25 * (academic_load / 100)
                                  + 0.2 * (s.get("financial_stress", 5) / 10)) * 100, 1)
    sleep_quality = round(sleep_component, 1)

    return {
        "stress_level": stress_level,
        "stress_probabilities": {label_encoder.classes_[i]: round(float(p) * 100, 1) for i, p in enumerate(proba)},
        "confidence": round(confidence * 100, 1),
        "burnout_risk": burnout_risk,
        "wellness_score": wellness_score,
        "productivity_score": productivity_score,
        "lifestyle_score": lifestyle_score,
        "health_score": health_score,
        "depression_risk": depression_risk,
        "anxiety_risk": anxiety_risk,
        "sleep_quality": sleep_quality,
        "model_used": type(model).__name__,
        "transformed_features": X,
        "raw_model": model,
    }
