import math
import json
from pathlib import Path

import joblib
import pandas as pd


PROJECT_ROOT = (
    Path(__file__)
    .resolve()
    .parents[1]
)

MODELS_DIR = (
    PROJECT_ROOT
    / "04_Models"
)


RISK_MODEL = joblib.load(
    MODELS_DIR
    / "risk_model_B_logistic.joblib"
)


with open(
    MODELS_DIR
    / "risk_input_contract.json",
    "r",
    encoding="utf-8"
) as file:
    RISK_CONTRACT = json.load(file)


RISK_FEATURES = (
    RISK_CONTRACT["features"]
)


def validate_risk_input(academic_data):
    if not isinstance(academic_data, dict):
        raise ValueError("Risk input must be a JSON object")

    missing = [
        feature
        for feature in RISK_FEATURES
        if feature not in academic_data
    ]

    extra = [
        feature
        for feature in academic_data
        if feature not in RISK_FEATURES
    ]

    if missing:
        raise ValueError(
            "Missing risk features: " + ", ".join(missing)
        )

    if extra:
        raise ValueError(
            "Unexpected risk features: " + ", ".join(extra)
        )

    for feature in RISK_FEATURES:
        value = academic_data[feature]

        if value is None:
            raise ValueError(f"{feature} cannot be None")

        if isinstance(value, bool):
            raise ValueError(
                f"{feature} must not be Boolean"
            )

        if not isinstance(value, (int, float)):
            raise ValueError(
                f"{feature} must be a numeric value"
            )

        if not math.isfinite(value):
            raise ValueError(
                f"{feature} must be finite"
            )

        # Giới hạn phòng vệ tạm thời, không phải
        # miền giá trị chuẩn của từng đặc trưng UCI.
        if abs(value) > 1_000_000:
            raise ValueError(
                f"{feature} exceeds the safety limit"
            )

    return True


def predict_academic_risk(
    academic_data
):
    validate_risk_input(
        academic_data
    )

    model_input = pd.DataFrame(
        [academic_data],
        columns=RISK_FEATURES
    )

    prediction = (
        RISK_MODEL
        .predict(
            model_input
        )[0]
    )

    probabilities = (
        RISK_MODEL
        .predict_proba(
            model_input
        )[0]
    )

    probability_map = {
        str(label):
            round(
                float(probability),
                6
            )

        for label, probability
        in zip(
            RISK_MODEL.classes_,
            probabilities
        )
    }

    return {
        "predicted_status":
            str(prediction),

        "probabilities":
            probability_map
    }
