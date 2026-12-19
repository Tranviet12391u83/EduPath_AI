import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

from eaut_feature_scaler_v1 import EAUTFeatureScaler


class EAUTKMeans:
    def __init__(self, n_clusters=3):
        if not isinstance(n_clusters, int) or n_clusters < 2:
            raise ValueError("n_clusters must be >= 2")

        self.n_clusters = n_clusters
        self.feature_scaler = EAUTFeatureScaler()
        self.model = KMeans(
            n_clusters=n_clusters,
            random_state=42,
            n_init=10
        )
        self.is_fitted = False

    def fit(self, df):
        if len(df) < self.n_clusters:
            raise ValueError(
                "Not enough records for selected clusters"
            )

        scaled = self.feature_scaler.fit_transform(df)

        if len(np.unique(scaled.to_numpy(), axis=0)) < self.n_clusters:
            raise ValueError(
                "Not enough distinct records for clustering"
            )

        self.model.fit(scaled)
        self.is_fitted = True
        return self

    def predict(self, df):
        if not self.is_fitted:
            raise ValueError("K-Means model has not been fitted")

        scaled = self.feature_scaler.transform(df)
        return self.model.predict(scaled)

    def fit_predict(self, df):
        self.fit(df)
        return self.predict(df)

    def cluster_summary(self, df):
        labels = self.predict(df)

        result = df.copy()
        result["cluster_id"] = labels

        return result.groupby("cluster_id").agg(
            student_count=("cluster_id", "size"),
            avg_gpa=("gpa_4", "mean"),
            avg_attendance=("attendance_rate", "mean"),
            avg_failed_courses=("failed_courses", "mean")
        ).reset_index()
