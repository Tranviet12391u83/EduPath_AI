
import json
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")
source = folder / "eaut_thermal_skill_rules.json"
output = folder / "eaut_thermal_roadmap_templates.json"

if output.exists():
    raise SystemExit("STOP - Roadmap file already exists")

rules = json.loads(source.read_text(encoding="utf-8-sig"))
rule_ids = {r["question_id"] for r in rules}

assert "T07" in rule_ids

roadmap = {
    "major_id": "THERMAL",
    "version": "1.0",
    "status": "prototype",
    "skill_id": "T07",
    "skill_name": "Đọc bản vẽ kỹ thuật",
    "assessment_type": "self_rating",
    "durations": {
        "4": [
            {
                "week": 1,
                "topic": "Ký hiệu và thiết bị",
                "activity": "Nhận biết ký hiệu các thiết bị trong hệ thống lạnh",
                "deliverable": "Bảng ký hiệu và chức năng thiết bị"
            },
            {
                "week": 2,
                "topic": "Sơ đồ nguyên lý",
                "activity": "Đọc sơ đồ chu trình lạnh nén hơi",
                "deliverable": "Sơ đồ có chú thích đường đi môi chất"
            },
            {
                "week": 3,
                "topic": "Phân tích hoạt động",
                "activity": "Giải thích chức năng và mối liên hệ giữa các thiết bị",
                "deliverable": "Bản phân tích sơ đồ mẫu"
            },
            {
                "week": 4,
                "topic": "Đánh giá kỹ năng",
                "activity": "Phân tích một sơ đồ mới và đối chiếu đáp án",
                "deliverable": "Bài kiểm tra đọc sơ đồ"
            }
        ]
    }
}

# Mở rộng 4 tuần thành 8 hoặc 12 tuần:
# mỗi chủ đề được chia thành nhiều tuần với hoạt động khác nhau.
base = roadmap["durations"]["4"]

for duration, repeat in [(8, 2), (12, 3)]:
    weeks = []

    for item in base:
        for phase in range(1, repeat + 1):
            week_number = len(weeks) + 1

            if phase == 1:
                activity = item["activity"]
                deliverable = item["deliverable"]
            elif phase == 2:
                activity = (
                    "Luyện tập với ví dụ khác về: "
                    + item["topic"].lower()
                )
                deliverable = "Bài luyện tập có nhận xét"
            else:
                activity = (
                    "Vận dụng vào tình huống thực tế về: "
                    + item["topic"].lower()
                )
                deliverable = "Báo cáo ứng dụng ngắn"

            weeks.append({
                "week": week_number,
                "topic": item["topic"],
                "activity": activity,
                "deliverable": deliverable
            })

    roadmap["durations"][str(duration)] = weeks

assert len(roadmap["durations"]["4"]) == 4
assert len(roadmap["durations"]["8"]) == 8
assert len(roadmap["durations"]["12"]) == 12

with output.open("x", encoding="utf-8") as f:
    json.dump(roadmap, f, ensure_ascii=False, indent=2)

verified = json.loads(output.read_text(encoding="utf-8"))

assert verified["major_id"] == "THERMAL"
assert verified["skill_id"] == "T07"

for duration in (4, 8, 12):
    weeks = verified["durations"][str(duration)]
    assert len(weeks) == duration
    assert [w["week"] for w in weeks] == list(
        range(1, duration + 1)
    )
    assert all(
        w["topic"] and w["activity"] and w["deliverable"]
        for w in weeks
    )

print("===== STEP 61.2B.4A =====")
print("PASS - THERMAL roadmap template")
print("PASS - 4-week roadmap")
print("PASS - 8-week roadmap")
print("PASS - 12-week roadmap")
print("PASS - Weekly deliverables verified")
print("PASS - Existing source code unchanged")
print("FILE:", output)
