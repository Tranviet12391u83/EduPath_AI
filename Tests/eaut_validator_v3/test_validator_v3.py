import csv
import importlib.util
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "03_Machine_Learning" / "eaut_data_validator_v3.py"
SCHEMA = ROOT / "01_Data" / "eaut" / "eaut_student_schema_v2.json"

spec = importlib.util.spec_from_file_location("validator_v3", VALIDATOR)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with SCHEMA.open(encoding="utf-8-sig") as f:
    schema = json.load(f)

columns = schema["columns"]


def sample(student_id="TEST001"):
    return {
        "student_id": student_id,
        "major": "IT",
        "semester": "3",
        "academic_year": "2026-2027",
        "assessment_date": "2026-11-11",
        "gpa_4": "3.2",
        "credits_earned": "45",
        "credits_expected": "50",
        "failed_courses": "1",
        "academic_warning": "none",
        "study_hours_per_week": "15",
        "attendance_rate": "90",
        "data_source": "real",
        "consent_status": "yes",
    }


def run_case(rows):
    with tempfile.TemporaryDirectory() as folder:
        csv_path = Path(folder) / "test.csv"

        with csv_path.open(
            "w", encoding="utf-8", newline=""
        ) as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

        return module.validate(
            csv_path=csv_path,
            schema_path=SCHEMA,
        )


def check(name, rows, valid, invalid, eligible):
    result = run_case(rows)

    passed = (
        result["valid_rows"] == valid
        and result["invalid_rows"] == invalid
        and result["eligible_real_rows"] == eligible
        and result["total_rows"] == len(rows)
    )

    print(
        ("PASS" if passed else "FAIL"),
        name,
        f"valid={result['valid_rows']}",
        f"invalid={result['invalid_rows']}",
        f"eligible={result['eligible_real_rows']}",
    )

    return passed


results = []

results.append(check("T01_valid", [sample()], 1, 0, 1))

r = sample()
r["gpa_4"] = "4.5"
results.append(check("T02_gpa", [r], 0, 1, 0))

r = sample()
r["credits_earned"] = "60"
results.append(check("T03_credit_overplan", [r], 1, 0, 1))

r = sample()
r["assessment_date"] = "2026-02-30"
results.append(check("T04_invalid_date", [r], 0, 1, 0))

results.append(check(
    "T05_duplicate",
    [sample("DUP001"), sample("DUP001")],
    0, 2, 0
))

r = sample()
r["gpa_4"] = ""
results.append(check("T06_missing_gpa", [r], 0, 1, 0))

r = sample()
r["major"] = "UNKNOWN_MAJOR"
results.append(check("T07_invalid_major", [r], 0, 1, 0))

r = sample()
r["data_source"] = "synthetic"
results.append(check("T08_synthetic", [r], 1, 0, 0))

r = sample()
r["consent_status"] = "no"
results.append(check("T09_no_consent", [r], 1, 0, 0))

r = sample()
r["academic_year"] = "2026-2028"
results.append(check("T10_academic_year", [r], 0, 1, 0))

print()
print("===== TEST SUMMARY =====")
print("PASS:", sum(results))
print("FAIL:", len(results) - sum(results))

if not all(results):
    raise SystemExit(1)
