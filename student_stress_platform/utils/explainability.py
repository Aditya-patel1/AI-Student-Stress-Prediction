"""
utils/explainability.py
------------------------
Explainable AI helpers built on SHAP. Given a fitted tree-based model and
a single transformed input row, returns per-feature contributions toward
the predicted class so the UI can render a "why this prediction" chart.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
import shap

logger = logging.getLogger(__name__)


def explain_prediction(model: Any, transformed_row: pd.DataFrame, predicted_class_index: int) -> pd.DataFrame:
    """
    Compute SHAP values for a single prediction.

    Returns a DataFrame with columns [feature, shap_value, abs_value],
    sorted by absolute impact, ready to plot as a bar chart.
    """
    try:
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(transformed_row)

        # Different libraries return slightly different shapes:
        # - list of arrays (one per class) for some sklearn/xgboost versions
        # - a single 3D array (rows, features, classes) for newer SHAP versions
        if isinstance(shap_values, list):
            class_values = shap_values[predicted_class_index][0]
        else:
            arr = np.asarray(shap_values)
            if arr.ndim == 3:
                class_values = arr[0, :, predicted_class_index]
            else:
                class_values = arr[0]

        df = pd.DataFrame({
            "feature": transformed_row.columns,
            "shap_value": class_values,
        })
        df["abs_value"] = df["shap_value"].abs()
        df = df.sort_values("abs_value", ascending=False).reset_index(drop=True)
        return df
    except Exception:  # noqa: BLE001
        logger.exception("SHAP explanation failed")
        return pd.DataFrame(columns=["feature", "shap_value", "abs_value"])


def top_risk_factors(shap_df: pd.DataFrame, top_n: int = 5) -> list[dict]:
    """Return the top N features pushing the prediction toward higher stress."""
    if shap_df.empty:
        return []
    risky = shap_df[shap_df["shap_value"] > 0].head(top_n)
    return [
        {"feature": _pretty_name(r["feature"]), "impact": round(float(r["shap_value"]), 3)}
        for _, r in risky.iterrows()
    ]


def top_protective_factors(shap_df: pd.DataFrame, top_n: int = 5) -> list[dict]:
    """Return the top N features pushing the prediction toward lower stress."""
    if shap_df.empty:
        return []
    protective = shap_df[shap_df["shap_value"] < 0].sort_values("shap_value").head(top_n)
    return [
        {"feature": _pretty_name(r["feature"]), "impact": round(float(r["shap_value"]), 3)}
        for _, r in protective.iterrows()
    ]


def _pretty_name(feature: str) -> str:
    return feature.replace("_", " ").title()
