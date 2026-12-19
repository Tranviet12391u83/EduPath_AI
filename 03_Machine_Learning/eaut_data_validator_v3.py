import csv
import json
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "01_Data" / "eaut"

CSV_PATH = DATA_DIR / "eaut_students_v2.csv"
SCHEMA_PATH = DATA_DIR / "eaut_student_schema_v2.json"

INTEGER_FIELDS = {
    "semester",
    "credits_earned",
    "credits_expected",
    "failed_courses",
}

NUMERIC_FIELDS = INTEGER_FIELDS | {
    "gpa_4",
    "study_hours_per_week",
    "attendance_rate",
}


def valid_academic_year(value):
    match = re.fullmatch(r"(\d{4})-(\d{4})", value)

    if not match:
        return False

    return int(match.group(2)) == int(match.group(1)) + 1


def valid_date(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False

    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def validate(csv_path=CSV_PATH, schema_path=SCHEMA_PATH):
    with open(schema_path, "r", encoding="utf-8-sig") as f:
        schema = json.load(f)

    columns = schema["columns"]
    ranges = schema["numeric_ranges"]

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        if reader.fieldnames != columns:
            raise ValueError("CSV columns do not match Schema v2")

        rows = list(reader)

    counts = Counter(
        (row.get("student_id") or "").strip()
        for row in rows
        if (row.get("student_id") or "").strip()
    )

    valid_count = 0
    invalid_count = 0
    eligible_count = 0
    errors = []

    for line_number, row in enumerate(rows, start=2):
        problems = []

        if None in row:
            problems.append("Unexpected extra columns")

        for column in columns:
            value = row.get(column)

            if value is None or not str(value).strip():
                problems.append(f"{column}: missing")

        student_id = (row.get("student_id") or "").strip()

        if student_id and counts[student_id] > 1:
            problems.append("student_id: duplicate")

        major = (row.get("major") or "").strip()
        source = (row.get("data_source") or "").strip()
        consent = (row.get("consent_status") or "").strip()
        warning = (row.get("academic_warning") or "").strip()

        for value, key, allowed in [
            (major, "major", schema["allowed_majors"]),
            (source, "data_source", schema["allowed_sources"]),
            (consent, "consent_status", schema["allowed_consent"]),
            (
                warning,
                "academic_warning",
                schema["allowed_academic_warning"],
            ),
        ]:
            if value and value not in allowed:
                problems.append(f"{key}: invalid")

        academic_year = (row.get("academic_year") or "").strip()
        assessment_date = (row.get("assessment_date") or "").strip()

        if academic_year and not valid_academic_year(academic_year):
            problems.append("academic_year: invalid")

        if assessment_date and not valid_date(assessment_date):
            problems.append("assessment_date: invalid")

        for field in NUMERIC_FIELDS:
            raw = (row.get(field) or "").strip()

            if not raw:
                continue

            try:
                value = float(raw)

                if not math.isfinite(value):
                    raise ValueError

                minimum, maximum = ranges[field]

                if not minimum <= value <= maximum:
                    problems.append(f"{field}: out of range")

                if field in INTEGER_FIELDS and not value.is_integer():
                    problems.append(f"{field}: must be integer")

            except ValueError:
                problems.append(f"{field}: invalid number")

        if problems:
            invalid_count += 1
            errors.append({
                "line": line_number,
                "errors": problems,
            })
        else:
            valid_count += 1

            policy = schema["training_policy"]

            eligible = (
                (not policy.get("require_real_data", False)
                 or source == "real")
                and
                (not policy.get("require_consent", False)
                 or consent == "yes")
                and
                (not policy.get("exclude_synthetic", False)
                 or source != "synthetic")
                and
                (not policy.get("exclude_unknown", False)
                 or (
                     source != "unknown"
                     and consent != "unknown"
                 ))
            )

            if eligible:
                eligible_count += 1

    return {
        "total_rows": len(rows),
        "valid_rows": valid_count,
        "invalid_rows": invalid_count,
        "eligible_real_rows": eligible_count,
        "errors": errors,
    }


if __name__ == "__main__":
    result = validate()

    print("===== EAUT VALIDATOR V3 =====")
    print("TOTAL:", result["total_rows"])
    print("VALID:", result["valid_rows"])
    print("INVALID:", result["invalid_rows"])
    print("ELIGIBLE REAL:", result["eligible_real_rows"])

    for item in result["errors"]:
        print(
            "Line",
            item["line"],
            ":",
            "; ".join(item["errors"]),
        )

    print("===== VALIDATION FINISHED =====")
