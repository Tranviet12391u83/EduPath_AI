import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "gpa_normalized",
    "credit_progress_ratio",
    "failed_courses",
    "study_hours_per_week",
    "attendance_normalized"
]

def build_features(df):
    required = [
        "gpa_4",
        "credits_earned",
        "credits_expected",
        "failed_courses",
        "study_hours_per_week",
        "attendance_rate"
    ]

    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))

    data = df.copy()

    for col in required:
        data[col] = pd.to_numeric(data[col], errors="raise")

    if data[required].isna().any().any():
        raise ValueError("Missing numeric values")

    if not np.isfinite(data[required].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite numeric values")

    if not data["gpa_4"].between(0, 4).all():
        raise ValueError("GPA out of range")

    if not data["credits_earned"].between(0, 300).all():
        raise ValueError("Earned credits out of range")

    if not data["credits_expected"].between(1, 300).all():
        raise ValueError("Expected credits out of range")

    if not data["failed_courses"].between(0, 100).all():
        raise ValueError("Failed courses out of range")

    if not data["study_hours_per_week"].between(0, 168).all():
        raise ValueError("Study hours out of range")

    if not data["attendance_rate"].between(0, 100).all():
        raise ValueError("Attendance out of range")

    for col in ["credits_earned", "credits_expected", "failed_courses"]:
        if not (data[col] % 1 == 0).all():
            raise ValueError(col + " must be an integer")

    data["gpa_normalized"] = data["gpa_4"] / 4.0

    data["credit_progress_ratio"] = (
        data["credits_earned"] / data["credits_expected"]
    )

    data["attendance_normalized"] = (
        data["attendance_rate"] / 100.0
    )

    return data[FEATURE_COLUMNS].copy()
