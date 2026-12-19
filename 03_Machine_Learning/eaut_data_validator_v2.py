import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "01_Data" / "eaut"

CSV_PATH = DATA_DIR / "eaut_students_v1.csv"
SCHEMA_PATH = DATA_DIR / "eaut_student_schema_v1.json"

NUMERIC_FIELDS = {
    "semester",
    "gpa_4",
    "credits_earned",
    "credits_expected",
    "study_hours_per_week",
    "attendance_rate",
}

INTEGER_FIELDS = {
    "semester",
    "credits_earned",
    "credits_expected",
}


def validate():
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"CSV not found: {CSV_PATH}")

    if not SCHEMA_PATH.is_file():
        raise FileNotFoundError(f"Schema not found: {SCHEMA_PATH}")

    with SCHEMA_PATH.open("r", encoding="utf-8-sig") as f:
        schema = json.load(f)

    columns = schema["columns"]
    ranges = schema["numeric_ranges"]

    with CSV_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        reader = csv.DictReader(f)

        if reader.fieldnames != columns:
            raise ValueError(
                "CSV columns do not match schema"
            )

        rows = list(reader)

    from collections import Counter

    id_counts = Counter(
        (row.get("student_id") or "").strip()
        for row in rows
        if (row.get("student_id") or "").strip()
    )
    valid_count = 0
    eligible_count = 0
    invalid_count = 0
    errors = []

    for line_number, row in enumerate(rows, start=2):
        row_errors = []

        if None in row:
            row_errors.append("Unexpected extra columns")

        for column in columns:
            value = row.get(column)

            if value is None or not str(value).strip():
                row_errors.append(f"{column}: missing")

        student_id = (row.get("student_id") or "").strip()

        if student_id and id_counts[student_id] > 1:
            row_errors.append("student_id: duplicate")

        major = (row.get("major") or "").strip()

        if major and major not in schema["allowed_majors"]:
            row_errors.append("major: invalid")

        source = (row.get("data_source") or "").strip()
        consent = (row.get("consent_status") or "").strip()

        if source and source not in schema["allowed_sources"]:
            row_errors.append("data_source: invalid")

        if consent and consent not in schema["allowed_consent"]:
            row_errors.append("consent_status: invalid")

        for field in NUMERIC_FIELDS:
            raw = (row.get(field) or "").strip()

            if not raw:
                continue

            try:
                value = float(raw)

                if not math.isfinite(value):
                    raise ValueError()

                minimum, maximum = ranges[field]

                if not minimum <= value <= maximum:
                    row_errors.append(
                        f"{field}: out of range"
                    )

                if field in INTEGER_FIELDS and not value.is_integer():
                    row_errors.append(
                        f"{field}: must be integer"
                    )

            except ValueError:
                row_errors.append(
                    f"{field}: invalid number"
                )

        if row_errors:
            invalid_count += 1
            errors.append({
                "line": line_number,
                "errors": row_errors,
            })
        else:
            valid_count += 1

            if source == "real" and consent == "yes":
                eligible_count += 1

    report = {
        "total_rows": len(rows),
        "valid_rows": valid_count,
        "invalid_rows": invalid_count,
        "eligible_real_rows": eligible_count,
        "errors": errors,
    }

    return report


if __name__ == "__main__":
    result = validate()

    print("===== EAUT DATA VALIDATION =====")
    print("TOTAL:", result["total_rows"])
    print("VALID:", result["valid_rows"])
    print("INVALID:", result["invalid_rows"])
    print("ELIGIBLE REAL:", result["eligible_real_rows"])

    if result["errors"]:
        print("ERROR DETAILS:")
        for item in result["errors"]:
            print(
                "Line", item["line"],
                ":", "; ".join(item["errors"])
            )

    print("===== VALIDATION FINISHED =====")