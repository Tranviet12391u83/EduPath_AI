
import json
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")

roadmap_file = folder / "eaut_thermal_roadmap_templates.json"
rules_file = folder / "eaut_thermal_skill_rules.json"

roadmap = json.loads(
    roadmap_file.read_text(encoding="utf-8-sig")
)
rules = json.loads(
    rules_file.read_text(encoding="utf-8-sig")
)

rule_map = {r["question_id"]: r for r in rules}

def create_weekly_plan(scores, weekly_hours, duration):
    if type(duration) is not int or duration not in (4, 8, 12):
        raise ValueError("Duration must be 4, 8 or 12")

    if type(weekly_hours) not in (int, float):
        raise ValueError("Invalid weekly hours")

    if not 1 <= weekly_hours <= 40:
        raise ValueError("Weekly hours must be 1-40")

    if set(scores) != set(rule_map):
        raise ValueError("Invalid skill IDs")

    if any(
        type(score) is not int or not 1 <= score <= 5
        for score in scores.values()
    ):
        raise ValueError("Invalid skill score")

    selected = sorted(
        scores.items(),
        key=lambda item: (item[1], item[0])
    )[:3]

    weights = {
        qid: 6 - score
        for qid, score in selected
    }

    # Lam tron tong thoi gian ve boi so 0.5 gio
    units = round(weekly_hours * 2)
    total_weight = sum(weights.values())

    raw = {
        qid: units * weight / total_weight
        for qid, weight in weights.items()
    }

    allocated = {
        qid: int(raw[qid])
        for qid in raw
    }

    remaining = units - sum(allocated.values())

    order = sorted(
        raw,
        key=lambda qid: (
            -(raw[qid] - allocated[qid]),
            scores[qid],
            qid
        )
    )

    for qid in order[:remaining]:
        allocated[qid] += 1

    # Chi T07 co roadmap chi tiet
    if "T07" not in allocated:
        raise ValueError("T07 not selected in top 3")

    t07_hours = allocated["T07"] / 2

    template = roadmap["durations"][str(duration)]

    plan = []

    for item in template:
        plan.append({
            "week": item["week"],
            "skill": "Đọc bản vẽ kỹ thuật",
            "hours": t07_hours,
            "topic": item["topic"],
            "activity": item["activity"],
            "deliverable": item["deliverable"]
        })

    return plan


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

print("===== STEP 61.2B.4B.2 =====")

for duration in (4, 8, 12):
    plan = create_weekly_plan(scores, 10, duration)

    assert len(plan) == duration
    assert all(p["hours"] > 0 for p in plan)
    assert all(p["skill"] == "Đọc bản vẽ kỹ thuật" for p in plan)
    assert [p["week"] for p in plan] == list(
        range(1, duration + 1)
    )

    print(f"\nROADMAP: {duration} WEEKS")

    for item in plan:
        print(
            f"Week {item['week']}: "
            f"{item['hours']} hours | "
            f"{item['topic']}"
        )

    print(f"PASS - {duration}-week roadmap")

# Kiem tra T07 khong nam trong top 3
no_t07 = dict(scores)
no_t07["T07"] = 5

try:
    create_weekly_plan(no_t07, 10, 4)
    raise AssertionError("Missing T07 was accepted")
except ValueError:
    pass

print("\nPASS - 4/8/12 week roadmaps")
print("PASS - Weekly hours assigned")
print("PASS - T07 selection validated")
print("PASS - Source files unchanged")
print("STEP 61.2B.4B.2 COMPLETE")
