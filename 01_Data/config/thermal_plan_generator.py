
import json
import math
from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parent


def load_json(filename):
    path = CONFIG_DIR / filename
    return json.loads(path.read_text(encoding="utf-8-sig"))


def generate_thermal_plan(
    scores, t10, t11, t12, weekly_hours, duration
):
    rules = load_json("eaut_thermal_skill_rules.json")
    questions = load_json("eaut_thermal_questions.json")
    mapping = load_json("eaut_thermal_goal_mapping.json")
    roadmap_data = load_json(
        "eaut_thermal_roadmaps_4_8_12.json"
    )

    skill_ids = {r["question_id"] for r in rules}
    question_map = {q["id"]: q for q in questions}
    assessment_data = load_json("eaut_thermal_learning_assessments.json")
    assessment_lookup = {
        (sid, topic["topic"]): topic
        for sid, skill in assessment_data["skills"].items()
        for topic in skill["topics"]
    }
    roadmaps = roadmap_data["roadmaps"]

    if not isinstance(scores, dict) or set(scores) != skill_ids:
        raise ValueError("Invalid skill IDs")

    if any(
        type(v) is not int or not 1 <= v <= 5
        for v in scores.values()
    ):
        raise ValueError("Invalid skill scores")

    answers = {"T10": t10, "T11": t11, "T12": t12}

    for qid, answer in answers.items():
        if (
            not isinstance(answer, str)
            or answer not in question_map[qid]["options"]
        ):
            raise ValueError(f"Invalid {qid}")

    if type(duration) is not int or duration not in (4, 8, 12):
        raise ValueError("Invalid duration")

    if type(weekly_hours) not in (int, float):
        raise ValueError("Invalid weekly hours")

    if not math.isfinite(weekly_hours):
        raise ValueError("Non-finite weekly hours")

    if not 1 <= weekly_hours <= 40:
        raise ValueError("Weekly hours must be 1-40")

    if not float(weekly_hours * 2).is_integer():
        raise ValueError("Hours must be multiples of 0.5")

    if set(roadmaps) != skill_ids:
        raise ValueError("Roadmap and skill IDs mismatch")

    # 1. Tinh diem uu tien theo muc tieu
    career_ids = set(mapping["T10"][t10])
    goal_ids = set(mapping["T11"][t11])
    user_ids = set(mapping["T12"][t12])

    ranked = []

    for qid in sorted(skill_ids):
        score = scores[qid]

        bonus = (
            2 * (qid in career_ids)
            + 1 * (qid in goal_ids)
            + 2 * (qid in user_ids)
        )

        priority_score = 6 - score + bonus

        if score <= 2:
            reason = "Củng cố nền tảng"
        elif bonus > 0:
            reason = "Phát triển theo mục tiêu"
        else:
            reason = "Luyện tập và nâng cao"

        ranked.append({
            "skill_id": qid,
            "self_rating": score,
            "priority_score": priority_score,
            "reason": reason
        })

    ranked.sort(
        key=lambda item: (
            -item["priority_score"],
            item["self_rating"],
            item["skill_id"]
        )
    )

    # 2. Chon so ky nang phu hop voi thoi gian
    total_units = int(weekly_hours * 2)
    skill_count = min(3, total_units, len(ranked))
    selected = ranked[:skill_count]

    # 3. Moi ky nang nhan toi thieu 0.5 gio
    allocated = {
        item["skill_id"]: 1
        for item in selected
    }

    remaining = total_units - skill_count

    weights = {
        item["skill_id"]: item["priority_score"]
        for item in selected
    }

    weight_sum = sum(weights.values())

    raw = {
        qid: remaining * weight / weight_sum
        for qid, weight in weights.items()
    }

    for qid, value in raw.items():
        allocated[qid] += math.floor(value)

    leftover = total_units - sum(allocated.values())

    order = sorted(
        weights,
        key=lambda qid: (
            -(raw[qid] - math.floor(raw[qid])),
            -weights[qid],
            qid
        )
    )

    for qid in order[:leftover]:
        allocated[qid] += 1

    # 4. Tao ke hoach theo tuan
    weeks = []

    for week_number in range(1, duration + 1):
        activities = []

        for item in selected:
            qid = item["skill_id"]

            template = roadmaps[qid]["durations"][str(duration)]
            content = template[week_number - 1]

            assessment_item = assessment_lookup[(qid, content["topic"])]
            activities.append({
                **item,
                "skill_name": roadmaps[qid]["skill_name"],
                "hours": allocated[qid] / 2,
                "topic": content["topic"],
                "activity": content["activity"],
                "deliverable": content["deliverable"],
                "learning_objective": assessment_item["learning_objective"],
                "learning_activity": assessment_item["learning_activity"],
                "assessment_deliverable": assessment_item["deliverable"],
                "assessment_criteria": assessment_item["assessment_criteria"]
            })

        total = sum(a["hours"] for a in activities)

        if abs(total - weekly_hours) > 1e-9:
            raise AssertionError("Weekly hours mismatch")

        if any(a["hours"] < 0.5 for a in activities):
            raise AssertionError("Zero-hour skill detected")

        weeks.append({
            "week": week_number,
            "total_hours": total,
            "activities": activities
        })

    return {
        "major_id": "THERMAL",
        "duration_weeks": duration,
        "weekly_hours": weekly_hours,
        "selected_skills": selected,
        "weeks": weeks,
        "assessment_type": "self_rating",
        "status": "prototype"
    }
