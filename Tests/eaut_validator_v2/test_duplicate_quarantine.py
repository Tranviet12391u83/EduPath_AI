import csv
import importlib.util
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

VALIDATOR = (
    ROOT / "03_Machine_Learning" /
    "eaut_data_validator_v2.py"
)

SCHEMA = (
    ROOT / "01_Data" / "eaut" /
    "eaut_student_schema_v1.json"
)

spec = importlib.util.spec_from_file_location(
    "eaut_validator_v2", VALIDATOR
)

module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

columns = [
    "student_id",
    "major",
    "semester",
    "gpa_4",
    "credits_earned",
    "credits_expected",
    "study_hours_per_week",
    "attendance_rate",
    "data_source",
    "consent_status",
]

row = {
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

with tempfile.TemporaryDirectory(
    prefix="edupath_duplicate_test_"
) as temp:

    test_csv = Path(temp) / "duplicate_test.csv"

    with test_csv.open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=columns
        )
        writer.writeheader()
        writer.writerow(row)
        writer.writerow(dict(row))

    module.CSV_PATH = test_csv
    module.SCHEMA_PATH = SCHEMA

    result = module.validate()

print("===== DUPLICATE QUARANTINE TEST =====")

checks = {
    "TotalRows": result["total_rows"] == 2,
    "ValidRows": result["valid_rows"] == 0,
    "InvalidRows": result["invalid_rows"] == 2,
    "EligibleRows": result["eligible_real_rows"] == 0,
    "BothRowsFlagged": (
        len(result["errors"]) == 2
        and all(
            "student_id: duplicate" in item["errors"]
            for item in result["errors"]
        )
        and sorted(
            item["line"] for item in result["errors"]
        ) == [2, 3]
    ),
}

passed = 0

for name, ok in checks.items():
    status = "PASS" if ok else "FAIL"
    print(f"{status}: {name}")

    if ok:
        passed += 1

print()
print(f"TOTAL: {result['total_rows']}")
print(f"VALID: {result['valid_rows']}")
print(f"INVALID: {result['invalid_rows']}")
print(f"ELIGIBLE REAL: {result['eligible_real_rows']}")
print()
print(f"RESULT: {passed}/5 PASS")
print("PRODUCTION DATA NOT MODIFIED")

if passed != 5:
    raise SystemExit(1)