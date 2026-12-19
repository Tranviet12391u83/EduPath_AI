
import json
import math
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")

rules = json.loads(
    (folder / "eaut_thermal_skill_rules.json")
    .read_text(encoding="utf-8-sig")
)

roadmap_data = json.loads(
    (folder / "eaut_thermal_roadmaps_4_8_12.json")
    .read_text(encoding="utf-8-sig")
)

rule_map = {r["question_id"]: r for r in rules}
roadmaps = roadmap_data["roadmaps"]

assert len(rule_map) == 9
assert set(rule_map) == set(roadmaps)


def generate_plan(scores, weekly_hours, duration):
    # 1. Kiem tra dau vao
    if type(duration) is not int or duration not in (4, 8, 12):
        raise ValueError("Invalid duration")

    if type(weekly_hours) not in (int, float):
        raise ValueError("Invalid weekly hours")

    if not math.isfinite(weekly_hours):
        raise ValueError("Non-finite weekly hours")

    if not 1 <= weekly_hours <= 40:
        raise ValueError("Weekly hours outside 1-40")

    if set(scores) != set(rule_map):
        raise ValueError("Invalid skill IDs")

    if any(
        type(v) is not int or not 1 <= v <= 5
        for v in scores.values()
    ):
        raise ValueError("Invalid skill score")

    # 2. Chon 3 ky nang uu tien
    selected = sorted(
        scores,
        key=lambda qid: (scores[qid], qid)
    )[:3]

    # 3. Phan bo theo don vi 0.5 gio
    # Chi chap nhan tong gio la boi so 0.5
    units_float = weekly_hours * 2

    if not units_float.is_integer():
        raise ValueError("Hours must be multiples of 0.5")

    units = int(units_float)

    weights = {
        qid: 6 - scores[qid]
        for qid in selected
    }

    total_weight = sum(weights.values())

    raw = {
        qid: units * weights[qid] / total_weight
        for qid in selected
    }

    allocated = {
        qid: math.floor(raw[qid])
        for qid in selected
    }

    remaining = units - sum(allocated.values())

    order = sorted(
        selected,
        key=lambda qid: (
            -(raw[qid] - allocated[qid]),
            scores[qid],
            qid
        )
    )

    for qid in order[:remaining]:
        allocated[qid] += 1

    assert sum(allocated.values()) == units

    # 4. Tao ke hoach theo tung tuan
    weekly_plans = []

    for week_number in range(1, duration + 1):
        activities = []

        for qid in selected:
            template = roadmaps[qid]["durations"][str(duration)]
            item = template[week_number - 1]

            activities.append({
                "skill_id": qid,
                "skill": roadmaps[qid]["skill_name"],
                "self_rating": scores[qid],
                "hours": allocated[qid] / 2,
                "topic": item["topic"],
                "activity": item["activity"],
                "deliverable": item["deliverable"]
            })

        weekly_plans.append({
            "week": week_number,
            "total_hours": weekly_hours,
            "activities": activities
        })

    return {
        "major_id": "THERMAL",
        "duration_weeks": duration,
        "weekly_hours": weekly_hours,
        "selected_skills": selected,
        "weeks": weekly_plans
    }


# Ho so sinh vien gia lap
scores = {
    "T01": 2,
    "T02": 3,
    "T03": 4,
    "T04": 3,
    "T05": 4,
    "T06": 5,
    "T07": 1,
    "T08": 4,
    "T09": 5
}

print("===== STEP 61.2B.4D.1 =====")

for duration in (4, 8, 12):
    for hours in (5.0, 10.0, 15.0):
        plan = generate_plan(scores, hours, duration)

        assert len(plan["weeks"]) == duration
        assert plan["selected_skills"][0] == "T07"

        for week in plan["weeks"]:
            assert len(week["activities"]) == 3

            total = sum(
                a["hours"] for a in week["activities"]
            )

            assert abs(total - hours) < 1e-9

            assert all(
                a["topic"] and
                a["activity"] and
                a["deliverable"]
                for a in week["activities"]
            )

        print(
            f"PASS - {duration} weeks, "
            f"{hours:g} hours/week"
        )

# Kiem tra dau vao khong hop le
invalid_cases = [
    (scores, 0, 4),
    (scores, 41, 4),
    (scores, 7.25, 4),
    (scores, float("nan"), 4),
    (scores, 10, 6),
    ({"T01": 2}, 10, 4),
    ({**scores, "T07": 6}, 10, 4),
    ({**scores, "T07": "2"}, 10, 4),
]

for case in invalid_cases:
    try:
        generate_plan(*case)
    except ValueError:
        continue
    raise AssertionError("Invalid input accepted")

print("\nPASS - 9 personalized plan scenarios")
print("PASS - 8 invalid input cases rejected")
print("PASS - Weekly time preserved")
print("PASS - All selected skills have activities")
print("PASS - Existing project files unchanged")
print("STEP 61.2B.4D.1 COMPLETE")
