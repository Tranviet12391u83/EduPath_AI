from pathlib import Path
from typing import Dict, Any
import json

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "01_Data" / "config"

EXCLUDED = {"IT", "THERMAL"}

def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def get_supported_majors():
    catalog = load_json(CONFIG / "eaut_majors.json")
    return {
        item["id"]: item
        for item in catalog
        if item["id"] not in EXCLUDED
    }

def get_major_data(major_id):
    major_id = str(major_id).upper()

    majors = get_supported_majors()

    if major_id not in majors:
        raise ValueError("Unsupported major")

    prefix = f"eaut_{major_id.lower()}"

    questions = load_json(
        CONFIG / f"{prefix}_questions.json"
    )

    rules = load_json(
        CONFIG / f"{prefix}_skill_rules.json"
    )

    return {
        "major": majors[major_id],
        "questions": questions,
        "rules": rules
    }

def analyze_skills(major_id, answers: Dict[str, int]):
    data = get_major_data(major_id)

    rules = data["rules"]
    expected = {
        rule["question_id"] for rule in rules
    }

    if not isinstance(answers, dict):
        raise ValueError("Answers must be a dictionary")

    if set(answers) != expected:
        raise ValueError(
            "Answers must contain exactly the "
            "required question IDs"
        )

    results = []

    for rule in rules:
        qid = rule["question_id"]
        score = answers[qid]

        if type(score) is not int or not 1 <= score <= 5:
            raise ValueError(
                f"Invalid score for {qid}"
            )

        gap = 5 - score

        results.append({
            "question_id": qid,
            "skill": rule["skill"],
            "current_level": score,
            "target_level": 5,
            "gap": gap,
            "priority": rule["priority_rule"][str(score)],
            "suggested_activity": rule["suggested_activity"]
        })

    results.sort(
        key=lambda item: (
            -item["gap"],
            item["question_id"]
        )
    )

    average = round(
        sum(item["current_level"] for item in results)
        / len(results),
        2
    )

    return {
        "major_id": major_id.upper(),
        "assessment_type": "self_assessment",
        "analysis_method": "rule_based",
        "target_level_note": (
            "Level 5 is a provisional planning target, "
            "not an official EAUT competency standard."
        ),
        "average_score": average,
        "skill_gaps": results,
        "priority_skills": [
            item["skill"]
            for item in results
            if item["gap"] >= 2
        ]
    }

def recommend(major_id, answers):
    analysis = analyze_skills(major_id, answers)

    recommendations = []

    for item in analysis["skill_gaps"]:
        if item["gap"] == 0:
            action = (
                "Duy tr? n?ng l?c v? th?c h?nh "
                "t?nh hu?ng n?ng cao."
            )
        else:
            action = item["suggested_activity"]

        recommendations.append({
            "skill": item["skill"],
            "priority": item["priority"],
            "gap": item["gap"],
            "activity": action
        })

    return {
        "major_id": major_id.upper(),
        "method": "rule_based",
        "recommendations": recommendations
    }

def generate_roadmap(
    major_id,
    answers,
    duration_weeks=8
):
    if type(duration_weeks) is not int:
        raise ValueError("Invalid duration")

    if duration_weeks not in (4, 8, 12):
        raise ValueError(
            "Duration must be 4, 8 or 12 weeks"
        )

    analysis = analyze_skills(major_id, answers)
    recommendations = recommend(major_id, answers)

    tasks = recommendations["recommendations"]

    weeks = []

    for week_number in range(1, duration_weeks + 1):
        selected = [
            tasks[(week_number - 1 + offset) % len(tasks)]
            for offset in range(3)
        ]

        week_tasks = []

        for index, item in enumerate(selected, 1):
            week_tasks.append({
                "task_id": (
                    f"{major_id.upper()}-"
                    f"W{week_number:02d}-T{index}"
                ),
                "skill": item["skill"],
                "title": (
                    f"Tu?n {week_number}: "
                    f"{item['skill']}"
                ),
                "description": item["activity"],
                "completed": False
            })

        weeks.append({
            "week": week_number,
            "tasks": week_tasks
        })

    return {
        "major_id": major_id.upper(),
        "duration_weeks": duration_weeks,
        "total_tasks": duration_weeks * 3,
        "analysis_method": "rule_based",
        "status": "generated",
        "average_score": analysis["average_score"],
        "weeks": weeks
    }
