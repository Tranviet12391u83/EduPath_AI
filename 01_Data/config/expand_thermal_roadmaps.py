
import json
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")

source = folder / "eaut_thermal_all_skill_roadmaps.json"
output = folder / "eaut_thermal_roadmaps_4_8_12.json"

if output.exists():
    raise SystemExit("STOP - Output already exists")

data = json.loads(source.read_text(encoding="utf-8-sig"))
roadmaps = data["roadmaps"]

assert len(roadmaps) == 9

def expand_weeks(base_weeks, phases):
    result = []

    for item in base_weeks:
        for phase in range(1, phases + 1):
            if phase == 1:
                activity = item["activity"]
                deliverable = item["deliverable"]

            elif phase == 2:
                activity = (
                    "Luyện tập bổ sung và phân tích "
                    "ví dụ về: " + item["topic"]
                )
                deliverable = (
                    "Bài luyện tập có tự đánh giá"
                )

            else:
                activity = (
                    "Vận dụng kiến thức vào tình huống "
                    "thực tế hoặc mô phỏng về: "
                    + item["topic"]
                )
                deliverable = (
                    "Báo cáo ứng dụng hoặc bài tập tình huống"
                )

            result.append({
                "week": len(result) + 1,
                "topic": item["topic"],
                "phase": phase,
                "activity": activity,
                "deliverable": deliverable
            })

    return result


expanded = {}

for qid, skill_data in roadmaps.items():
    base = skill_data["weeks"]

    assert len(base) == 4

    expanded[qid] = {
        "skill_name": skill_data["skill_name"],
        "durations": {
            "4": expand_weeks(base, 1),
            "8": expand_weeks(base, 2),
            "12": expand_weeks(base, 3)
        }
    }

result = {
    "major_id": "THERMAL",
    "version": "1.1",
    "status": "prototype",
    "assessment_type": "self_rating",
    "roadmaps": expanded
}

assert len(result["roadmaps"]) == 9

for qid, skill in expanded.items():
    for duration in (4, 8, 12):
        weeks = skill["durations"][str(duration)]

        assert len(weeks) == duration
        assert [w["week"] for w in weeks] == list(
            range(1, duration + 1)
        )
        assert all(
            w["topic"] and w["activity"] and w["deliverable"]
            for w in weeks
        )

with output.open("x", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

verified = json.loads(output.read_text(encoding="utf-8"))

assert len(verified["roadmaps"]) == 9

total_weeks = sum(
    len(weeks)
    for skill in verified["roadmaps"].values()
    for weeks in skill["durations"].values()
)

assert total_weeks == 9 * (4 + 8 + 12)

print("===== STEP 61.2B.4C.2 =====")
print("PASS - 9 skills expanded")
print("PASS - 27 roadmap variants")
print("PASS - 4/8/12 week durations")
print("PASS - 216 weekly learning activities")
print("PASS - JSON verified")
print("PASS - Original files preserved")
print("FILE:", output)
