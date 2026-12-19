import csv
import importlib.util
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VALIDATOR_PATH = (
    ROOT / "03_Machine_Learning" /
    "eaut_data_validator_v1.py"
)
SCHEMA_PATH = (
    ROOT / "01_Data" / "eaut" /
    "eaut_student_schema_v1.json"
)
REPORT_PATH = Path(__file__).with_name("test_report.txt")

spec = importlib.util.spec_from_file_location(
    "eaut_validator_test_module", VALIDATOR_PATH
)
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)

with SCHEMA_PATH.open("r", encoding="utf-8-sig") as f:
    schema = json.load(f)

columns = schema["columns"]

base = {
    "student_id": "TEST001",
    "major": "IT",
    "semester": "5",
    "gpa_4": "2.8",
    "credits_earned": "81",
    "credits_expected": "85",
    "study_hours_per_week": "15",
    "attendance_rate": "90",
    "data_source": "real",
    "consent_status": "yes",
}

cases = [
    ("valid_real", {}, True, True),
    (
        "valid_synthetic",
        {"data_source": "synthetic"},
        True, False
    ),
    (
        "gpa_out_of_range",
        {"gpa_4": "4.5"},
        False, False
    ),
    (
        "gpa_missing",
        {"gpa_4": ""},
        False, False
    ),
    (
        "invalid_major",
        {"major": "OTHER"},
        False, False
    ),
    (
        "invalid_semester",
        {"semester": "0"},
        False, False
    ),
    (
        "negative_credits",
        {"credits_earned": "-1"},
        False, False
    ),
    (
        "attendance_over_100",
        {"attendance_rate": "120"},
        False, False
    ),
    (
        "duplicate_student_id",
        {"student_id": "TEST001"},
        False, False
    ),
    (
        "no_consent",
        {"consent_status": "no"},
        True, False
    ),
]

results = []

with tempfile.TemporaryDirectory(
    prefix="edupath_validator_"
) as temp:

    temp_dir = Path(temp)
    temp_csv = temp_dir / "test_students.csv"

    original_csv = validator.CSV_PATH
    original_schema = validator.SCHEMA_PATH

    try:
        validator.CSV_PATH = temp_csv
        validator.SCHEMA_PATH = SCHEMA_PATH

        for index, (
            name, overrides, expected_valid, expected_eligible
        ) in enumerate(cases):

            row = dict(base)
            row["student_id"] = f"TEST{index:03d}"
            row.update(overrides)

            rows = [row]

            if name == "duplicate_student_id":
                first = dict(base)
                first["student_id"] = "TEST001"
                rows = [first, dict(first)]

            with temp_csv.open(
                "w", encoding="utf-8", newline=""
            ) as f:
                writer = csv.DictWriter(
                    f, fieldnames=columns
                )
                writer.writeheader()
                writer.writerows(rows)

            result = validator.validate()

            if name == "duplicate_student_id":
                actual_valid = (
                    result["valid_rows"] == 1 and
                    result["invalid_rows"] == 1
                )
                actual_eligible = (
                    result["eligible_real_rows"] == 1
                )
            else:
                actual_valid = (
                    result["valid_rows"] == 1 and
                    result["invalid_rows"] == 0
                )
                actual_eligible = (
                    result["eligible_real_rows"] == 1
                )

            if name == "duplicate_student_id":
                passed = (
                    result["valid_rows"] == 1
                    and result["invalid_rows"] == 1
                    and result["eligible_real_rows"] == 1
                )
            else:
                passed = (
                    actual_valid == expected_valid
                    and actual_eligible == expected_eligible
                )
            results.append(
                (name, passed, result)
            )

    finally:
        validator.CSV_PATH = original_csv
        validator.SCHEMA_PATH = original_schema

lines = ["===== EAUT VALIDATOR TEST REPORT ====="]

passed_count = 0

for name, passed, result in results:
    status = "PASS" if passed else "FAIL"

    if passed:
        passed_count += 1

    line = (
        f"{status}: {name} | "
        f"valid={result['valid_rows']} | "
        f"invalid={result['invalid_rows']} | "
        f"eligible={result['eligible_real_rows']}"
    )

    lines.append(line)
    print(line)

summary = f"RESULT: {passed_count}/{len(cases)} PASS"
lines.append(summary)

REPORT_PATH.write_text(
    "\n".join(lines) + "\n",
    encoding="utf-8"
)

print()
print(summary)
print("REPORT:", REPORT_PATH)
print("PRODUCTION DATA NOT MODIFIED")

if passed_count != len(cases):
    raise SystemExit(1)