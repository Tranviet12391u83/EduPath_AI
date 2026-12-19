
import json
from pathlib import Path
from collections import Counter

folder = Path(r"D:\EduPath_AI\01_Data\config")

roadmap_file = folder / "eaut_thermal_roadmaps_4_8_12.json"
rules_file = folder / "eaut_thermal_skill_rules.json"
original_file = folder / "eaut_thermal_all_skill_roadmaps.json"

def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

data = load_json(roadmap_file)
rules = load_json(rules_file)
original = load_json(original_file)

roadmaps = data["roadmaps"]
expected_ids = {r["question_id"] for r in rules}

errors = []
warnings = []
total_activities = 0

if data.get("major_id") != "THERMAL":
    errors.append("Incorrect major_id")

if set(roadmaps) != expected_ids:
    errors.append("Skill IDs do not match rules")

for qid, skill in roadmaps.items():

    rule = next(
        (r for r in rules if r["question_id"] == qid),
        None
    )

    if rule is None:
        errors.append(f"{qid}: missing skill rule")
        continue

    if skill.get("skill_name") != rule["skill"]:
        errors.append(f"{qid}: skill name mismatch")

    durations = skill.get("durations", {})

    if set(durations) != {"4", "8", "12"}:
        errors.append(f"{qid}: invalid durations")

    for duration in (4, 8, 12):
        weeks = durations.get(str(duration), [])

        if len(weeks) != duration:
            errors.append(
                f"{qid}: incorrect {duration}-week length"
            )

        numbers = [w.get("week") for w in weeks]

        if numbers != list(range(1, duration + 1)):
            errors.append(
                f"{qid}: invalid week numbering"
            )

        for item in weeks:
            total_activities += 1

            for field in (
                "topic",
                "activity",
                "deliverable"
            ):
                value = item.get(field)

                if not isinstance(value, str) or not value.strip():
                    errors.append(
                        f"{qid}: empty {field} "
                        f"at week {item.get('week')}"
                    )

        activities = [
            w.get("activity", "").strip().casefold()
            for w in weeks
            if isinstance(w.get("activity"), str)
        ]

        duplicates = [
            text for text, count
            in Counter(activities).items()
            if text and count > 1
        ]

        if duplicates:
            warnings.append(
                f"{qid}: repeated activities "
                f"in {duration}-week roadmap"
            )

    # Verify original 4-week content is preserved
    original_weeks = original["roadmaps"][qid]["weeks"]
    current_weeks = durations.get("4", [])

    if len(original_weeks) != len(current_weeks):
        errors.append(f"{qid}: original length changed")
    else:
        for old, new in zip(original_weeks, current_weeks):
            for field in (
                "week",
                "topic",
                "activity",
                "deliverable"
            ):
                if old.get(field) != new.get(field):
                    errors.append(
                        f"{qid}: original {field} changed"
                    )

print("===== STEP 61.2B.4C.3 =====")
print("Skills:", len(roadmaps))
print("Roadmap variants:", sum(
    len(s.get("durations", {}))
    for s in roadmaps.values()
))
print("Weekly activities:", total_activities)

print("\nERRORS:", len(errors))
for error in errors:
    print("ERROR:", error)

print("\nWARNINGS:", len(warnings))
for warning in warnings:
    print("WARNING:", warning)

if errors:
    print("\nFAIL - Roadmap validation")
    raise SystemExit(1)

assert len(roadmaps) == 9
assert total_activities == 216

print("\nPASS - 9 skills validated")
print("PASS - 27 roadmap variants")
print("PASS - 216 weekly activities")
print("PASS - Original 4-week content preserved")
print("PASS - Structural validation")
print("STEP 61.2B.4C.3 COMPLETE")
