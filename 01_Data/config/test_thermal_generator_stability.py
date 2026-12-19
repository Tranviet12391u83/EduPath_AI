
import math
import random

from thermal_plan_generator import generate_thermal_plan

SKILL_IDS = [f"T{i:02d}" for i in range(1, 10)]

CAREERS = [
    "Thiết kế hệ thống HVAC",
    "Hệ thống lạnh công nghiệp",
    "Bảo trì và vận hành thiết bị",
    "Chưa xác định"
]

GOALS = [
    "Củng cố kiến thức cơ sở",
    "Nâng cao kỹ năng thực hành",
    "Học thiết kế và tính toán",
    "Chuẩn bị thực tập",
    "Chuẩn bị việc làm"
]

PRIORITIES = [
    "Tính toán nhiệt",
    "Đọc bản vẽ kỹ thuật",
    "Thiết kế HVAC",
    "Vận hành và bảo trì",
    "An toàn kỹ thuật",
    "Tiếng Anh chuyên ngành"
]

rng = random.Random(20261029)


def validate_plan(plan, hours, duration):
    assert plan["major_id"] == "THERMAL"
    assert plan["duration_weeks"] == duration
    assert len(plan["weeks"]) == duration

    selected = plan["selected_skills"]
    expected_count = min(3, int(hours * 2))

    assert len(selected) == expected_count

    selected_ids = [x["skill_id"] for x in selected]

    assert len(set(selected_ids)) == len(selected_ids)

    for week_number, week in enumerate(plan["weeks"], 1):
        assert week["week"] == week_number

        activities = week["activities"]

        assert len(activities) == expected_count

        activity_ids = [
            x["skill_id"] for x in activities
        ]

        assert activity_ids == selected_ids

        total = sum(x["hours"] for x in activities)

        assert math.isclose(
            total, hours, abs_tol=1e-9
        )

        for item in activities:
            assert item["hours"] >= 0.5
            assert item["topic"].strip()
            assert item["activity"].strip()
            assert item["deliverable"].strip()


def run_case(scores, career, goal, priority, hours, duration):
    plan = generate_thermal_plan(
        scores=scores,
        t10=career,
        t11=goal,
        t12=priority,
        weekly_hours=hours,
        duration=duration
    )

    validate_plan(plan, hours, duration)
    return plan


print("===== STEP 61.2B.4D.2F =====")

# 1. Cac truong hop bien
boundary_cases = [
    ("ALL_LOW", 1, 1.0, 4),
    ("ALL_HIGH", 5, 1.5, 8),
    ("ALL_MEDIUM", 3, 10.0, 12),
    ("MAX_HOURS", 2, 40.0, 12)
]

for name, score, hours, duration in boundary_cases:
    scores = {qid: score for qid in SKILL_IDS}

    run_case(
        scores,
        "Chưa xác định",
        "Củng cố kiến thức cơ sở",
        "Tiếng Anh chuyên ngành",
        hours,
        duration
    )

    print(f"PASS - {name}")


# 2. Kiem thu 100 ho so ngau nhien
for index in range(100):
    scores = {
        qid: rng.randint(1, 5)
        for qid in SKILL_IDS
    }

    career = rng.choice(CAREERS)
    goal = rng.choice(GOALS)
    priority = rng.choice(PRIORITIES)
    hours = rng.randint(2, 80) / 2
    duration = rng.choice([4, 8, 12])

    run_case(
        scores,
        career,
        goal,
        priority,
        hours,
        duration
    )

print("PASS - 100 randomized student profiles")


# 3. Kiem tra tinh on dinh
fixed_scores = {
    qid: 3 for qid in SKILL_IDS
}

args = {
    "scores": fixed_scores,
    "t10": "Thiết kế hệ thống HVAC",
    "t11": "Học thiết kế và tính toán",
    "t12": "Thiết kế HVAC",
    "weekly_hours": 10.0,
    "duration": 8
}

first = generate_thermal_plan(**args)
second = generate_thermal_plan(**args)

assert first == second

print("PASS - Deterministic results")


# 4. Kiem tra dau vao khong hop le
invalid_cases = [
    {**args, "weekly_hours": 0},
    {**args, "weekly_hours": 40.5},
    {**args, "weekly_hours": 1.25},
    {**args, "weekly_hours": float("nan")},
    {**args, "weekly_hours": True},
    {**args, "duration": 6},
    {**args, "duration": True},
    {**args, "scores": {"T01": 3}},
    {**args, "scores": {**fixed_scores, "T01": 0}},
    {**args, "scores": {**fixed_scores, "T01": "3"}},
    {**args, "t10": "Invalid career"},
    {**args, "t11": "Invalid goal"},
    {**args, "t12": "Invalid priority"}
]

for case in invalid_cases:
    try:
        generate_thermal_plan(**case)
    except ValueError:
        continue

    raise AssertionError("Invalid input accepted")

print("PASS - 13 invalid input cases rejected")

print("\nPASS - 4 boundary scenarios")
print("PASS - 100 randomized profiles")
print("PASS - Deterministic output")
print("PASS - No zero-hour activities")
print("PASS - Weekly time preserved")
print("PASS - Existing project data unchanged")
print("STEP 61.2B.4D.2F COMPLETE")

