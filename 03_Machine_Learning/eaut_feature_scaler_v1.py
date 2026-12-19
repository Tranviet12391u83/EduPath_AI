import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from eaut_feature_engineering_v1 import (
    build_features,
    FEATURE_COLUMNS
)

class EAUTFeatureScaler:
    def __init__(self):
        self.scaler = StandardScaler()
        self.is_fitted = False

    def fit(self, df):
        features = build_features(df)

        if len(features) < 2:
            raise ValueError(
                "At least 2 records required for scaling"
            )

        self.scaler.fit(features[FEATURE_COLUMNS])
        self.is_fitted = True
        return self

    def transform(self, df):
        if not self.is_fitted:
            raise ValueError("Scaler has not been fitted")

        features = build_features(df)

        values = self.scaler.transform(
            features[FEATURE_COLUMNS]
        )

        if not np.isfinite(values).all():
            raise ValueError("Non-finite scaled values")

        return pd.DataFrame(
            values,
            columns=FEATURE_COLUMNS,
            index=features.index
        )

    def fit_transform(self, df):
        self.fit(df)
        return self.transform(df)
