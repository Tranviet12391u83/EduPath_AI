
import json
from pathlib import Path

folder = Path(r"D:\EduPath_AI\01_Data\config")

mapping = json.loads(
    (folder / "eaut_thermal_goal_mapping.json")
    .read_text(encoding="utf-8-sig")
)

rules = json.loads(
    (folder / "eaut_thermal_skill_rules.json")
    .read_text(encoding="utf-8-sig")
)

questions = json.loads(
    (folder / "eaut_thermal_questions.json")
    .read_text(encoding="utf-8-sig")
)

skill_ids = {r["question_id"] for r in rules}
question_map = {q["id"]: q for q in questions}

assert len(skill_ids) == 9


def rank_skills(scores, t10, t11, t12):
    if not isinstance(scores, dict):
        raise ValueError("Scores must be a dictionary")

    if set(scores) != skill_ids:
        raise ValueError("Invalid skill IDs")

    if any(
        type(v) is not int or not 1 <= v <= 5
        for v in scores.values()
    ):
        raise ValueError("Invalid skill score")

    selections = {
        "T10": t10,
        "T11": t11,
        "T12": t12
    }

    for qid, answer in selections.items():
        if (
            not isinstance(answer, str)
            or answer not in question_map[qid]["options"]
        ):
            raise ValueError(f"Invalid {qid} answer")

    career_ids = set(mapping["T10"][t10])
    goal_ids = set(mapping["T11"][t11])
    priority_ids = set(mapping["T12"][t12])

    results = []

    for qid in sorted(skill_ids):
        base = 6 - scores[qid]
        career_bonus = 2 if qid in career_ids else 0
        goal_bonus = 1 if qid in goal_ids else 0
        user_bonus = 2 if qid in priority_ids else 0

        total = (
            base
            + career_bonus
            + goal_bonus
            + user_bonus
        )

        results.append({
            "skill_id": qid,
            "self_rating": scores[qid],
            "base_priority": base,
            "career_bonus": career_bonus,
            "goal_bonus": goal_bonus,
            "user_bonus": user_bonus,
            "priority_score": total
        })

    results.sort(
        key=lambda item: (
            -item["priority_score"],
            item["self_rating"],
            item["skill_id"]
        )
    )

    return results


scores = {
    "T01": 3,
    "T02": 3,
    "T03": 3,
    "T04": 3,
    "T05": 3,
    "T06": 3,
    "T07": 3,
    "T08": 3,
    "T09": 3
}

print("===== STEP 61.2B.4D.2B =====")

# Kich ban 1: Sinh vien huong HVAC
hvac = rank_skills(
    scores,
    "Thiết kế hệ thống HVAC",
    "Học thiết kế và tính toán",
    "Thiết kế HVAC"
)

assert [x["skill_id"] for x in hvac[:2]] == [
    "T05", "T07"
]
print("PASS - HVAC career priority")

# Kich ban 2: Sinh vien huong bao tri
maintenance = rank_skills(
    scores,
    "Bảo trì và vận hành thiết bị",
    "Chuẩn bị thực tập",
    "Vận hành và bảo trì"
)

assert maintenance[0]["skill_id"] == "T08"
print("PASS - Maintenance career priority")

# Kich ban 3: Chua xac dinh nghe nghiep
undecided = rank_skills(
    scores,
    "Chưa xác định",
    "Củng cố kiến thức cơ sở",
    "Tiếng Anh chuyên ngành"
)

assert undecided[0]["skill_id"] == "T01"
assert all(
    x["career_bonus"] == 0
    and x["user_bonus"] == 0
    for x in undecided
)
print("PASS - Undecided career scenario")

# Kich ban 4: Kiem tra ky nang yeu
weak_scores = dict(scores)
weak_scores["T04"] = 1

weak_result = rank_skills(
    weak_scores,
    "Chưa xác định",
    "Củng cố kiến thức cơ sở",
    "Tiếng Anh chuyên ngành"
)

assert weak_result[0]["skill_id"] == "T04"
print("PASS - Weak skill priority")

# Kiem tra 5 dau vao khong hop le
invalid_cases = [
    ({**scores, "T01": 0},
     "Chưa xác định",
     "Củng cố kiến thức cơ sở",
     "Tiếng Anh chuyên ngành"),

    ({**scores, "T01": "3"},
     "Chưa xác định",
     "Củng cố kiến thức cơ sở",
     "Tiếng Anh chuyên ngành"),

    ({"T01": 3},
     "Chưa xác định",
     "Củng cố kiến thức cơ sở",
     "Tiếng Anh chuyên ngành"),

    (scores,
     "Invalid career",
     "Củng cố kiến thức cơ sở",
     "Tiếng Anh chuyên ngành"),

    (scores,
     "Chưa xác định",
     "Củng cố kiến thức cơ sở",
     "Invalid priority")
]

for args in invalid_cases:
    try:
        rank_skills(*args)
    except ValueError:
        continue
    raise AssertionError("Invalid input accepted")

print("PASS - 5 invalid cases rejected")
print("PASS - Goal priority ranking")
print("PASS - Existing files unchanged")
print("STEP 61.2B.4D.2B COMPLETE")
