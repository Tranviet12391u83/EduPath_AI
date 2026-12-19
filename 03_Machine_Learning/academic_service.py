
from risk_inference import predict_academic_risk
from cluster_inference import predict_student_cluster


def analyze_academic_profile(
    risk_data=None,
    cluster_data=None
):
    if risk_data is None and cluster_data is None:
        raise ValueError(
            "At least one academic input is required."
        )

    result = {
        "risk_prediction": None,
        "student_cluster": None,
        "analysis_status": "partial"
    }

    if risk_data is not None:
        result["risk_prediction"] = (
            predict_academic_risk(risk_data)
        )

    if cluster_data is not None:
        result["student_cluster"] = (
            predict_student_cluster(cluster_data)
        )

    if (
        result["risk_prediction"] is not None
        and result["student_cluster"] is not None
    ):
        result["analysis_status"] = "complete"

    return result
