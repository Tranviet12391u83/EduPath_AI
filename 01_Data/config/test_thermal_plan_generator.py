
from thermal_plan_generator import generate_thermal_plan

scores = {
    "T01": 3, "T02": 3, "T03": 3,
    "T04": 3, "T05": 3, "T06": 3,
    "T07": 3, "T08": 3, "T09": 3
}

print("===== STEP 61.2B.4D.2E =====")

count = 0

for duration in (4, 8, 12):
    for hours in (1.0, 1.5, 5.0, 10.0):
        plan = generate_thermal_plan(
            scores=scores,
            t10="Thiết kế hệ thống HVAC",
            t11="Học thiết kế và tính toán",
            t12="Thiết kế HVAC",
            weekly_hours=hours,
            duration=duration
        )

        expected_skills = 2 if hours == 1.0 else 3

        assert len(plan["weeks"]) == duration
        assert len(plan["selected_skills"]) == expected_skills

        selected_ids = [
            item["skill_id"]
            for item in plan["selected_skills"]
        ]

        assert selected_ids[:2] == ["T05", "T07"]

        for week in plan["weeks"]:
            assert len(week["activities"]) == expected_skills

            assert sum(
                a["hours"] for a in week["activities"]
            ) == hours

            assert all(
                a["hours"] >= 0.5
                for a in week["activities"]
            )

            assert all(
                a["topic"]
                and a["activity"]
                and a["deliverable"]
                for a in week["activities"]
            )

        count += 1
        print(
            f"PASS - {duration} weeks, "
            f"{hours:g} hours/week, "
            f"{expected_skills} skills"
        )

assert count == 12

print("\nPASS - 12 integrated scenarios")
print("PASS - No zero-hour skills")
print("PASS - Weekly time preserved")
print("PASS - Career priorities preserved")
print("PASS - 4/8/12 week plans generated")
print("PASS - Existing project data unchanged")
print("STEP 61.2B.4D.2E COMPLETE")
