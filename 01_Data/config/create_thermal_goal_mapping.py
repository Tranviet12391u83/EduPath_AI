
import json
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")

questions_file = folder / "eaut_thermal_questions.json"
rules_file = folder / "eaut_thermal_skill_rules.json"
output = folder / "eaut_thermal_goal_mapping.json"

if output.exists():
    raise SystemExit("STOP - Output already exists")

questions = json.loads(
    questions_file.read_text(encoding="utf-8-sig")
)
rules = json.loads(
    rules_file.read_text(encoding="utf-8-sig")
)

question_map = {q["id"]: q for q in questions}
skill_ids = {r["question_id"] for r in rules}

# Anh xa dinh huong nghe nghiep T10
career_mapping = {
    "Điều hòa không khí và thông gió": ["T05", "T07"],
    "Hệ thống lạnh công nghiệp": ["T04", "T08"],
    "Thiết kế hệ thống HVAC": ["T05", "T07"],
    "Bảo trì và vận hành thiết bị": ["T08", "T09"],
    "Năng lượng và tiết kiệm năng lượng": ["T01", "T02", "T06"],
    "Chưa xác định": []
}

# Anh xa muc tieu T11
goal_mapping = {
    "Củng cố kiến thức cơ sở": ["T01", "T02", "T03"],
    "Nâng cao kỹ năng thực hành": ["T07", "T08", "T09"],
    "Học thiết kế và tính toán": ["T02", "T05", "T07"],
    "Chuẩn bị thực tập": ["T07", "T08", "T09"],
    "Chuẩn bị việc làm": ["T05", "T08", "T09"]
}

# Anh xa ky nang uu tien T12
priority_mapping = {
    "Tính toán nhiệt": ["T01", "T02"],
    "Đọc bản vẽ kỹ thuật": ["T07"],
    "Thiết kế HVAC": ["T05", "T07"],
    "Vận hành và bảo trì": ["T08"],
    "An toàn kỹ thuật": ["T09"],
    "Tiếng Anh chuyên ngành": []
}

mapping = {
    "major_id": "THERMAL",
    "version": "1.0",
    "status": "prototype",
    "description": "Goal-to-skill mapping for roadmap priority",
    "T10": career_mapping,
    "T11": goal_mapping,
    "T12": priority_mapping,
    "unmapped_goals": {
        "Tiếng Anh chuyên ngành": (
            "Chưa có kỹ năng tiếng Anh chuyên ngành "
            "trong bộ T01-T09"
        )
    }
}

# Kiem tra moi lua chon deu duoc anh xa
for qid in ("T10", "T11", "T12"):
    assert qid in question_map
    assert question_map[qid]["type"] == "select"

    expected = set(question_map[qid]["options"])
    actual = set(mapping[qid])

    assert expected == actual, (
        f"{qid}: missing or extra options: "
        f"{expected.symmetric_difference(actual)}"
    )

    for option, ids in mapping[qid].items():
        assert isinstance(ids, list)
        assert len(ids) == len(set(ids))
        assert set(ids).issubset(skill_ids)

assert mapping["T10"]["Chưa xác định"] == []
assert mapping["T12"]["Tiếng Anh chuyên ngành"] == []

with output.open("x", encoding="utf-8") as f:
    json.dump(mapping, f, ensure_ascii=False, indent=2)

verified = json.loads(
    output.read_text(encoding="utf-8")
)

assert verified == mapping

print("===== STEP 61.2B.4D.2A =====")
print("PASS - T10 career mapping")
print("PASS - T11 learning goal mapping")
print("PASS - T12 priority skill mapping")
print("PASS - All select options validated")
print("PASS - All mapped skill IDs valid")
print("PASS - Unmapped English goal documented")
print("PASS - Existing project files unchanged")
print("FILE:", output)
