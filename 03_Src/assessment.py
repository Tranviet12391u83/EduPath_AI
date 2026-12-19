
import pandas as pd


SELF_LEVEL_SCORE_MAP = {
    1: 20,
    2: 40,
    3: 60,
    4: 80,
    5: 100
}


def normalize_self_assessment(level):

    if level not in SELF_LEVEL_SCORE_MAP:
        raise ValueError(
            "Self assessment must be 1-5."
        )

    return SELF_LEVEL_SCORE_MAP[level]


def calculate_current_skill(
    self_score,
    test_score,
    evidence_score=None
):

    if pd.isna(self_score):
        return None

    if pd.isna(test_score):
        return None

    if (
        evidence_score is None
        or pd.isna(evidence_score)
    ):

        score = (
            (0.2 / 0.7) * self_score
            + (0.5 / 0.7) * test_score
        )

    else:

        score = (
            0.2 * self_score
            + 0.5 * test_score
            + 0.3 * evidence_score
        )

    return round(
        score,
        2
    )
