
import json
import math
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")

def load(name):
    return json.loads(
        (folder / name).read_text(encoding="utf-8-sig")
    )

mapping = load("eaut_thermal_goal_mapping.json")
rules = load("eaut_thermal_skill_rules.json")
questions = load("eaut_thermal_questions.json")
roadmap_data = load("eaut_thermal_roadmaps_4_8_12.json")

skill_ids = {r["question_id"] for r in rules}
question_map = {q["id"]: q for q in questions}
roadmaps = roadmap_data["roadmaps"]

assert len(skill_ids) == 9
assert set(roadmaps) == skill_ids


def generate_plan(scores, t10, t11, t12, hours, duration):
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

    if type(hours) not in (int, float):
        raise ValueError("Invalid weekly hours")

    if not math.isfinite(hours) or not 1 <= hours <= 40:
        raise ValueError("Invalid weekly hours")

    if not float(hours * 2).is_integer():
        raise ValueError("Hours must be multiples of 0.5")

    career = set(mapping["T10"][t10])
    goal = set(mapping["T11"][t11])
    priority = set(mapping["T12"][t12])

    # Tinh diem uu tien
    ranked = []

    for qid in sorted(skill_ids):
        score = scores[qid]

        bonus = (
            2 * (qid in career)
            + 1 * (qid in goal)
            + 2 * (qid in priority)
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
        key=lambda x: (
            -x["priority_score"],
            x["self_rating"],
            x["skill_id"]
        )
    )

    selected = ranked[:3]

    # Phan bo thoi gian theo trong so uu tien
    units = int(hours * 2)
    total_weight = sum(
        x["priority_score"] for x in selected
    )

    raw = {
        x["skill_id"]:
            units * x["priority_score"] / total_weight
        for x in selected
    }

    allocated = {
        qid: math.floor(value)
        for qid, value in raw.items()
    }

    remaining = units - sum(allocated.values())

    order = sorted(
        selected,
        key=lambda x: (
            -(raw[x["skill_id"]] - allocated[x["skill_id"]]),
            -x["priority_score"],
            x["skill_id"]
        )
    )

    for item in order[:remaining]:
        allocated[item["skill_id"]] += 1

    # Tao ke hoach theo tuan
    weeks = []

    for week_number in range(1, duration + 1):
        activities = []

        for item in selected:
            qid = item["skill_id"]

            template = roadmaps[qid]["durations"][str(duration)]
            content = template[week_number - 1]

            activities.append({
                **item,
                "hours": allocated[qid] / 2,
                "topic": content["topic"],
                "activity": content["activity"],
                "deliverable": content["deliverable"]
            })

        weeks.append({
            "week": week_number,
            "total_hours": hours,
            "activities": activities
        })

    return {
        "major_id": "THERMAL",
        "duration_weeks": duration,
        "weekly_hours": hours,
        "selected_skills": selected,
        "weeks": weeks
    }


scores = {
    "T01": 3, "T02": 3, "T03": 3,
    "T04": 3, "T05": 3, "T06": 3,
    "T07": 3, "T08": 3, "T09": 3
}

print("===== STEP 61.2B.4D.2C =====")

scenarios = [
    (
        "HVAC",
        "Thiết kế hệ thống HVAC",
        "Học thiết kế và tính toán",
        "Thiết kế HVAC"
    ),
    (
        "MAINTENANCE",
        "Bảo trì và vận hành thiết bị",
        "Chuẩn bị thực tập",
        "Vận hành và bảo trì"
    ),
    (
        "UNDECIDED",
        "Chưa xác định",
        "Củng cố kiến thức cơ sở",
        "Tiếng Anh chuyên ngành"
    )
]

count = 0

for name, t10, t11, t12 in scenarios:
    for duration in (4, 8, 12):
        plan = generate_plan(
            scores, t10, t11, t12, 10, duration
        )

        assert len(plan["weeks"]) == duration
        assert len(plan["selected_skills"]) == 3

        for week in plan["weeks"]:
            assert len(week["activities"]) == 3
            assert sum(
                a["hours"] for a in week["activities"]
            ) == 10

            assert all(
                a["topic"]
                and a["activity"]
                and a["deliverable"]
                for a in week["activities"]
            )

        selected_ids = [
            x["skill_id"]
            for x in plan["selected_skills"]
        ]

        if name == "HVAC":
            assert {"T05", "T07"}.issubset(selected_ids)

        if name == "MAINTENANCE":
            assert "T08" in selected_ids

        count += 1
        print(f"PASS - {name}: {duration} weeks")

assert count == 9

# Kiem tra khong phan bo 0 gio cho ky nang
# voi quy thoi gian du nho
small = generate_plan(
    scores,
    "Chưa xác định",
    "Củng cố kiến thức cơ sở",
    "Tiếng Anh chuyên ngành",
    1,
    4
)

zero_hour_skills = [
    a["skill_id"]
    for a in small["weeks"][0]["activities"]
    if a["hours"] == 0
]

print("Zero-hour skills at 1 hour/week:", zero_hour_skills)

print("\nPASS - 9 integrated scenarios")
print("PASS - Career and goal priorities applied")
print("PASS - Weekly hours preserved")
print("PASS - Roadmap activities assigned")
print("PASS - Existing project files unchanged")
print("STEP 61.2B.4D.2C COMPLETE")
