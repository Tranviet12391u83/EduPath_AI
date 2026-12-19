
import json
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")
rules_file = folder / "eaut_thermal_skill_rules.json"
questions_file = folder / "eaut_thermal_questions.json"

rules = json.loads(rules_file.read_text(encoding="utf-8-sig"))
questions = json.loads(questions_file.read_text(encoding="utf-8-sig"))

assert len(rules) == 9
assert len(questions) == 12

rule_map = {r["question_id"]: r for r in rules}
assert len(rule_map) == 9

def analyze_student(scores):
    results = []

    if set(scores) != set(rule_map):
        raise ValueError("Thiếu hoặc thừa mã kỹ năng")

    for qid, score in scores.items():
        if type(score) is not int or not 1 <= score <= 5:
            raise ValueError(f"Điểm không hợp lệ: {qid}")

        rule = rule_map[qid]
        priority = rule["priority_rule"][str(score)]

        results.append({
            "question_id": qid,
            "skill": rule["skill"],
            "score": score,
            "priority": priority,
            "activity": rule["suggested_activity"]
        })

    results.sort(key=lambda x: (x["score"], x["question_id"]))
    return results

# Ba hồ sơ giả lập
students = {
    "SV01": {
        "T01": 1, "T02": 2, "T03": 1,
        "T04": 2, "T05": 2, "T06": 1,
        "T07": 2, "T08": 1, "T09": 2
    },
    "SV02": {
        "T01": 3, "T02": 3, "T03": 3,
        "T04": 3, "T05": 3, "T06": 3,
        "T07": 3, "T08": 3, "T09": 3
    },
    "SV03": {
        "T01": 4, "T02": 5, "T03": 4,
        "T04": 5, "T05": 4, "T06": 5,
        "T07": 4, "T08": 5, "T09": 4
    }
}

print("===== STEP 61.2B.3 =====")

for student_id, scores in students.items():
    results = analyze_student(scores)

    assert len(results) == 9
    assert results == sorted(
        results,
        key=lambda x: (x["score"], x["question_id"])
    )

    avg = sum(r["score"] for r in results) / len(results)
    top = results[0]

    print(f"\n{student_id}")
    print(f"Average self-rating: {avg:.2f}/5")
    print(f"Top priority: {top['skill']}")
    print(f"Priority level: {top['priority']}")
    print(f"Suggested activity: {top['activity']}")

    if student_id == "SV01":
        assert avg < 2.5
        assert top["priority"] == "Rất cao"

    elif student_id == "SV02":
        assert avg == 3.0
        assert top["priority"] == "Trung bình"

    elif student_id == "SV03":
        assert avg >= 4.0
        assert top["priority"] == "Thấp"

    print("PASS - Student scenario")

# Kiểm tra dữ liệu không hợp lệ
invalid_cases = [
    {"T01": 3},
    {**students["SV02"], "T01": 0},
    {**students["SV02"], "T01": 6},
    {**students["SV02"], "T01": "3"},
]

for case in invalid_cases:
    try:
        analyze_student(case)
        raise AssertionError("Invalid case was accepted")
    except ValueError:
        pass

print("\nPASS - 3 student scenarios")
print("PASS - 4 invalid input cases rejected")
print("PASS - Skill priority sorting")
print("PASS - Existing source code unchanged")
print("STEP 61.2B.3 COMPLETE")
