
import json
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")
rules_file = folder / "eaut_thermal_skill_rules.json"
t07_file = folder / "eaut_thermal_roadmap_templates.json"
output = folder / "eaut_thermal_all_skill_roadmaps.json"

if output.exists():
    raise SystemExit("STOP - Output already exists")

rules = json.loads(rules_file.read_text(encoding="utf-8-sig"))
t07 = json.loads(t07_file.read_text(encoding="utf-8-sig"))

# Moi ky nang gom 4 chu de theo thu tu hoc
topics = {
    "T01": [
        "Các đại lượng và trạng thái nhiệt động",
        "Định luật nhiệt động lực học",
        "Quá trình và chu trình nhiệt",
        "Giải bài tập tổng hợp"
    ],
    "T02": [
        "Dẫn nhiệt",
        "Đối lưu nhiệt",
        "Bức xạ nhiệt",
        "Bài toán truyền nhiệt tổng hợp"
    ],
    "T03": [
        "Áp suất và tính chất chất lưu",
        "Phương trình liên tục",
        "Phương trình năng lượng dòng chảy",
        "Tổn thất áp suất trong đường ống"
    ],
    "T04": [
        "Các bộ phận của hệ thống lạnh",
        "Nguyên lý chu trình lạnh nén hơi",
        "Phân tích thông số vận hành",
        "Bài tập phân tích chu trình lạnh"
    ],
    "T05": [
        "Nguyên lý điều hòa không khí",
        "Các thành phần hệ thống HVAC",
        "Phân tích sơ đồ hệ thống",
        "Bài tập ứng dụng HVAC"
    ],
    "T06": [
        "Phân loại thiết bị trao đổi nhiệt",
        "Nguyên lý hoạt động",
        "Các thông số đánh giá",
        "Bài tập lựa chọn thiết bị"
    ],
    "T08": [
        "Nhận biết thiết bị và dụng cụ",
        "Quy trình kiểm tra trước vận hành",
        "Giám sát thông số hoạt động",
        "Phân tích tình huống bảo trì"
    ],
    "T09": [
        "An toàn điện cơ bản",
        "An toàn môi chất lạnh",
        "Nhận diện rủi ro tại nơi làm việc",
        "Xử lý tình huống an toàn giả lập"
    ]
}

assert len(topics) == 8

roadmaps = {}

for rule in rules:
    qid = rule["question_id"]

    if qid == "T07":
        weeks = t07["durations"]["4"]

    else:
        weeks = []

        for index, topic in enumerate(topics[qid], start=1):
            weeks.append({
                "week": index,
                "topic": topic,
                "activity": (
                    "Học lý thuyết, xem ví dụ và "
                    "luyện tập về: " + topic
                ),
                "deliverable": (
                    "Bài tóm tắt hoặc bài tập "
                    "về: " + topic
                )
            })

    roadmaps[qid] = {
        "skill_name": rule["skill"],
        "duration_weeks": 4,
        "weeks": weeks
    }

assert len(roadmaps) == 9
assert set(roadmaps) == {
    f"T{i:02d}" for i in range(1, 10)
}

for qid, item in roadmaps.items():
    assert len(item["weeks"]) == 4
    assert [w["week"] for w in item["weeks"]] == [1, 2, 3, 4]
    assert all(
        w["topic"] and w["activity"] and w["deliverable"]
        for w in item["weeks"]
    )

# Kiem tra T07 duoc giu nguyen
assert roadmaps["T07"]["weeks"] == t07["durations"]["4"]

data = {
    "major_id": "THERMAL",
    "version": "1.0",
    "status": "prototype",
    "assessment_type": "self_rating",
    "roadmaps": roadmaps
}

with output.open("x", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

verified = json.loads(output.read_text(encoding="utf-8"))

assert len(verified["roadmaps"]) == 9
assert verified["roadmaps"]["T07"]["weeks"] == t07["durations"]["4"]

print("===== STEP 61.2B.4C.1 =====")
print("PASS - 9 skill roadmaps")
print("PASS - 4 weeks per skill")
print("PASS - 36 weekly learning activities")
print("PASS - T07 original roadmap preserved")
print("PASS - Vietnamese JSON verified")
print("PASS - Existing project files unchanged")
print("FILE:", output)
