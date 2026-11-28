"""
GmS Buddy experimental dataset task-family intelligence.

This module loads the locally trusted v0.2.1 model.
It does not store uploaded datasets or train on user data.

Important:
The model was benchmarked on synthetic scenarios only.
Its output is an experimental task-family suggestion,
not a validated scientific method or statistical test.
"""

from functools import lru_cache
from pathlib import Path
import math
import re

import joblib
import numpy as np
import pandas as pd


MODEL_PATH = (
    Path(__file__).resolve().parents[1]
    / "ml"
    / "v0_2"
    / "models_v0_2_1"
    / "gms_buddy_dataset_intelligence_v0_2_1.joblib"
)

EXPECTED_FEATURES = [
    "log_rows",
    "log_columns",
    "numeric_columns",
    "categorical_columns",
    "binary_columns",
    "identifier_columns",
    "date_columns",
    "missing_percent",
    "numeric_unique_ratio",
    "categorical_unique_ratio",
    "repeated_identifier_columns",
    "numeric_variation",
    "target_like_columns",
    "group_like_columns",
    "event_like_columns",
    "duration_like_columns",
    "high_dimensional",
    "small_sample",
    "numeric_skewness",
    "categorical_cardinality",
]

EXPECTED_CLASSES = {
    "classification",
    "clustering",
    "descriptive",
    "regression",
    "survival",
    "time_series",
}

MINIMUM_DISPLAY_SCORE = 0.55


@lru_cache(maxsize=1)
def _load_artifact():
    """Load and validate the trusted local model once per process."""

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Experimental Buddy model not found: {MODEL_PATH}"
        )

    artifact = joblib.load(MODEL_PATH)

    if not isinstance(artifact, dict):
        raise ValueError("Unexpected model artifact format.")

    if artifact.get("synthetic_data_only") is not True:
        raise ValueError("Model provenance check failed.")

    if artifact.get("real_world_validation_completed") is not False:
        raise ValueError("Unexpected model validation metadata.")

    if list(artifact.get("feature_names", [])) != EXPECTED_FEATURES:
        raise ValueError("Model feature schema does not match inference code.")

    model = artifact.get("model")

    if model is None or not hasattr(model, "predict_proba"):
        raise ValueError("Model does not support probability predictions.")

    if int(getattr(model, "n_features_in_", -1)) != len(EXPECTED_FEATURES):
        raise ValueError("Model feature count does not match expected schema.")

    model_classes = set(str(x) for x in getattr(model, "classes_", []))

    if model_classes != EXPECTED_CLASSES:
        raise ValueError("Model task-family classes do not match.")

    return artifact


def extract_features(df):
    """Extract the exact 20-feature schema used by the saved v0.2.1 model."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if df.empty or len(df.columns) == 0:
        raise ValueError("Dataset is empty.")

    numeric = []
    categorical = []
    binary = []
    identifiers = []
    dates = []
    variations = []
    skewness = []

    target_like = 0
    group_like = 0
    event_like = 0
    duration_like = 0

    for column in df.columns:
        series = df[column]
        name = str(column).lower()

        if series.isna().all():
            continue

        if re.search(
            r"outcome|target|response|diagnos|phenotype|endpoint|class_label|result_category",
            name,
        ):
            target_like += 1

        if re.search(
            r"group|arm|cohort|condition|treatment|exposure|population",
            name,
        ):
            group_like += 1

        if re.search(r"event|status|censor", name):
            event_like += 1

        if re.search(
            r"duration|followup|survival|time_to",
            name,
        ):
            duration_like += 1

        if re.search(
            r"(^id$|_id$|identifier|patient|subject|sample|participant|specimen|record_code|case_number|unit_key|row_identifier)",
            name,
        ):
            identifiers.append(column)
            continue

        is_numeric_dtype = pd.api.types.is_numeric_dtype(series)

        if is_numeric_dtype:
            converted = pd.to_numeric(series, errors="coerce")
            ratio = converted.notna().mean()
        else:
            converted = pd.to_numeric(series, errors="coerce")
            ratio = converted.notna().mean()

        if ratio >= 0.90:
            values = converted.dropna()
            unique = values.nunique()

            if unique <= 2:
                binary.append(column)
            else:
                numeric.append(column)

                if len(values) > 2:
                    mean = values.mean()
                    sd = values.std()

                    variations.append(
                        float(sd / (abs(mean) + 1e-8))
                    )

                    column_skew = values.skew()

                    skewness.append(
                        float(column_skew)
                        if np.isfinite(column_skew)
                        else 0.0
                    )

            continue

        date_name = bool(
            re.search(
                r"date|time|timestamp|visit|occasion|period",
                name,
            )
        )

        if not is_numeric_dtype and date_name:
            parsed = pd.to_datetime(
                series,
                errors="coerce",
                format="mixed",
            )

            if parsed.notna().mean() >= 0.70:
                dates.append(column)
                continue

        categorical.append(column)

        if series.nunique(dropna=True) <= 2:
            binary.append(column)

    repeated_identifiers = sum(
        int(df[column].duplicated().any())
        for column in identifiers
    )

    numeric_ratios = [
        df[column].nunique(dropna=True)
        / max(1, df[column].notna().sum())
        for column in numeric
    ]

    categorical_ratios = [
        df[column].nunique(dropna=True)
        / max(1, df[column].notna().sum())
        for column in categorical
    ]

    features = {
        "log_rows": math.log1p(len(df)),
        "log_columns": math.log1p(len(df.columns)),
        "numeric_columns": len(numeric),
        "categorical_columns": len(categorical),
        "binary_columns": len(binary),
        "identifier_columns": len(identifiers),
        "date_columns": len(dates),
        "missing_percent": float(df.isna().mean().mean() * 100),
        "numeric_unique_ratio": (
            float(np.mean(numeric_ratios))
            if numeric_ratios else 0.0
        ),
        "categorical_unique_ratio": (
            float(np.mean(categorical_ratios))
            if categorical_ratios else 0.0
        ),
        "repeated_identifier_columns": repeated_identifiers,
        "numeric_variation": (
            float(np.mean(variations))
            if variations else 0.0
        ),
        "target_like_columns": target_like,
        "group_like_columns": group_like,
        "event_like_columns": event_like,
        "duration_like_columns": duration_like,
        "high_dimensional": int(len(df.columns) > 20),
        "small_sample": int(len(df) < 50),
        "numeric_skewness": (
            float(np.mean(skewness))
            if skewness else 0.0
        ),
        "categorical_cardinality": (
            float(np.mean([
                df[column].nunique()
                for column in categorical
            ]))
            if categorical else 0.0
        ),
    }

    return features


def predict_task_family(df):
    """
    Return an experimental task-family suggestion.

    Scores are model output scores, not calibrated probabilities.
    """

    try:
        artifact = _load_artifact()
        features = extract_features(df)

        row = [
            float(features[name])
            for name in EXPECTED_FEATURES
        ]

        if not np.isfinite(np.asarray(row, dtype=float)).all():
            raise ValueError("Non-finite model input feature.")

        model = artifact["model"]
        model_input = pd.DataFrame([row], columns=EXPECTED_FEATURES)
        scores = model.predict_proba(model_input)[0]
        classes = [str(x) for x in model.classes_]

        ranked = sorted(
            [
                {
                    "task_family": label,
                    "score": round(float(score), 4),
                }
                for label, score in zip(classes, scores)
            ],
            key=lambda item: item["score"],
            reverse=True,
        )

        best = ranked[0]
        displayable = best["score"] >= MINIMUM_DISPLAY_SCORE

        return {
            "available": True,
            "status": "experimental",
            "model_version": str(artifact.get("version", "unknown")),
            "predicted_task_family": (
                best["task_family"] if displayable else None
            ),
            "model_score": best["score"],
            "suggestion_status": (
                "suggestion" if displayable else "inconclusive"
            ),
            "alternatives": ranked[:3],
            "message": (
                "Experimental task-family suggestion based on dataset structure. "
                "Confirm the intended research question and study design."
                if displayable else
                "The model did not produce a sufficiently strong suggestion. "
                "Please confirm the intended research task."
            ),
            "limitations": [
                "Trained and benchmarked on synthetic scenarios only.",
                "Not validated on real research datasets.",
                "Model scores are not calibrated confidence estimates.",
                "Dataset structure cannot establish researcher intent.",
                "This model does not select statistical tests.",
                "Uploaded data are not stored or added to model training.",
            ],
        }

    except Exception as exc:
        # ML failure must never break the normal dataset inspector.
        return {
            "available": False,
            "status": "unavailable",
            "predicted_task_family": None,
            "alternatives": [],
            "message": (
                "The experimental task suggestion is temporarily unavailable. "
                "The normal GmS Buddy dataset inspection remains available."
            ),
            "diagnostic": str(exc)[:300],
        }
