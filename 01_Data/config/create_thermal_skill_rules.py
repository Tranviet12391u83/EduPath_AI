
import json
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")

source = folder / "eaut_thermal_questions.json"
output = folder / "eaut_thermal_skill_rules.json"

if output.exists():
    raise SystemExit("STOP - File quy tắc đã tồn tại, không ghi đè.")

questions = json.loads(source.read_text(encoding="utf-8-sig"))
question_map = {q["id"]: q for q in questions}

skills = [
    ("T01", "Nhiệt động lực học", "Ôn các nguyên lý nhiệt động lực học và giải bài tập cơ bản"),
    ("T02", "Truyền nhiệt", "Ôn dẫn nhiệt, đối lưu, bức xạ và luyện bài tập"),
    ("T03", "Cơ học chất lưu", "Ôn áp suất, lưu lượng và tổn thất áp suất"),
    ("T04", "Chu trình lạnh", "Học cấu tạo và nguyên lý chu trình lạnh nén hơi"),
    ("T05", "Điều hòa không khí", "Tìm hiểu hệ thống HVAC và phân tích sơ đồ nguyên lý"),
    ("T06", "Thiết bị trao đổi nhiệt", "Tìm hiểu cấu tạo và ứng dụng thiết bị trao đổi nhiệt"),
    ("T07", "Đọc bản vẽ kỹ thuật", "Luyện đọc sơ đồ nguyên lý hệ thống lạnh"),
    ("T08", "Vận hành thiết bị lạnh", "Học quy trình kiểm tra, vận hành và bảo trì thiết bị"),
    ("T09", "An toàn kỹ thuật", "Ôn an toàn điện và an toàn khi làm việc với môi chất lạnh"),
]

rules = []

for qid, skill, activity in skills:
    assert qid in question_map
    assert question_map[qid]["type"] == "rating"

    rules.append({
        "question_id": qid,
        "skill": skill,
        "score_range": [1, 5],
        "priority_rule": {
            "1": "Rất cao",
            "2": "Cao",
            "3": "Trung bình",
            "4": "Thấp",
            "5": "Duy trì và nâng cao"
        },
        "suggested_activity": activity
    })

assert len(rules) == 9
assert len({r["question_id"] for r in rules}) == 9

with output.open("x", encoding="utf-8") as f:
    json.dump(rules, f, ensure_ascii=False, indent=2)

verified = json.loads(output.read_text(encoding="utf-8"))

assert len(verified) == 9
assert verified == rules

print("===== STEP 61.2B.2 =====")
print("PASS - 9 skill mappings")
print("PASS - Priority rules created")
print("PASS - Suggested activities created")
print("PASS - Vietnamese JSON verified")
print("PASS - Existing source code unchanged")
print("FILE:", output)
