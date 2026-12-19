
import json
import math
from pathlib import Path

import joblib
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "04_Models"

KMEANS = joblib.load(
    MODELS_DIR / "student_kmeans_k3.joblib"
)

SCALER = joblib.load(
    MODELS_DIR / "student_cluster_scaler.joblib"
)

with open(
    MODELS_DIR / "ml_feature_schema.json",
    encoding="utf-8"
) as f:
    SCHEMA = json.load(f)

with open(
    MODELS_DIR / "cluster_input_mapping.json",
    encoding="utf-8"
) as f:
    INPUT_MAPPING = json.load(f)

with open(
    MODELS_DIR / "cluster_metadata.json",
    encoding="utf-8"
) as f:
    METADATA = json.load(f)

FEATURES = SCHEMA["clustering"]["features"]


def predict_student_cluster(academic_data):
    if not isinstance(academic_data, dict):
        raise ValueError("Academic data must be a dictionary.")

    missing = [
        field for field in INPUT_MAPPING
        if field not in academic_data
    ]

    extra = [
        field for field in academic_data
        if field not in INPUT_MAPPING
    ]

    if missing:
        raise ValueError(
            "Missing clustering fields: " + ", ".join(missing)
        )

    if extra:
        raise ValueError(
            "Unexpected clustering fields: " + ", ".join(extra)
        )

    row = {}

    for web_field, model_feature in INPUT_MAPPING.items():
        value = academic_data[web_field]

        if value is None or isinstance(value, bool):
            raise ValueError(f"Invalid value: {web_field}")

        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            raise ValueError(
                f"{web_field} must be numeric."
            )

        if not math.isfinite(numeric_value):
            raise ValueError(
                f"{web_field} must be finite."
            )

        row[model_feature] = numeric_value

    model_input = pd.DataFrame(
        [row],
        columns=FEATURES
    )

    scaled = SCALER.transform(model_input)
    cluster_id = int(KMEANS.predict(scaled)[0])

    metadata = METADATA[str(cluster_id)]

    return {
        "cluster_id": cluster_id,
        "cluster_name": metadata["name"],
        "support_level": metadata["support"]
    }
