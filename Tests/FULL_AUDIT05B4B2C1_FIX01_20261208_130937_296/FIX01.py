import ast
import json
import hashlib
import difflib
import shutil
import sys
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
REPORT = Path(sys.argv[1])
BACKUP = Path(sys.argv[2])

DB = ROOT / "08_Database/edupath_k14.sqlite3"

ROUTER = ROOT / "06_Backend/eaut_simple_router.py"

PREVIOUS = ROOT / "Tests/FULL_AUDIT05B4B2B_20261208_130710_018"

CANDIDATE = PREVIOUS / "eaut_simple_router.candidate.py"

ORIGINAL = (
    ROOT / "99_Backups"
    / "FULL_AUDIT05B4B2B_20261208_130710_018"
    / "eaut_simple_router.py"
)

MAJORS = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def normalize(text):
    return text.replace(
        "\r\n", "\n"
    ).replace(
        "\r", "\n"
    ).rstrip("\n") + "\n"

print("=" * 65)
print("FULL AUDIT 05.B.4.B.2.C.1 FIX01")
print("=" * 65)

checks = {}
db_before = sha(DB)
router_before = sha(ROUTER)
candidate_before = None
modified = False

try:
    require(
        all(p.is_file() for p in [
            ROUTER, CANDIDATE, ORIGINAL
        ]),
        "Required files missing"
    )

    checks["Required files found"] = True

    source = ROUTER.read_text(
        encoding="utf-8-sig"
    )

    original = ORIGINAL.read_text(
        encoding="utf-8-sig"
    )

    candidate = CANDIDATE.read_text(
        encoding="utf-8-sig"
    )

    candidate_before = CANDIDATE.read_bytes()

    print("\n=== SOURCE BASELINE ===")
    print("Current router:", sha(ROUTER))
    print("Original router:", sha(ORIGINAL))

    require(
        normalize(source) == normalize(original),
        "Production router differs from sandbox baseline"
    )

    checks["Original router baseline verified"] = True

    old_literal = 'Literal["IT", "THERMAL"]'

    new_literal = (
        "Literal[" +
        ", ".join(json.dumps(m) for m in MAJORS) +
        "]"
    )

    old_constraint = "CHECK(major IN ('IT', 'THERMAL'))"

    new_constraint = (
        "CHECK(major IN (" +
        ", ".join("'" + m + "'" for m in MAJORS) +
        "))"
    )

    require(
        source.count(old_literal) == 1 and
        source.count(old_constraint) == 1,
        "Source anchors changed"
    )

    checks["Source anchors verified"] = True

    expected = source.replace(
        old_literal, new_literal, 1
    ).replace(
        old_constraint, new_constraint, 1
    )

    ast.parse(expected)
    ast.parse(candidate)

    checks["Python syntax verified"] = True

    diff = "\n".join(
        difflib.unified_diff(
            candidate.splitlines(),
            expected.splitlines(),
            fromfile="sandbox_candidate",
            tofile="expected_candidate",
            lineterm=""
        )
    )

    (REPORT / "CANDIDATE_DIFF.txt").write_text(
        diff,
        encoding="utf-8"
    )

    print("\n=== CANDIDATE COMPARISON ===")
    print("Exact match:", candidate == expected)
    print(
        "Normalized match:",
        normalize(candidate) == normalize(expected)
    )

    require(
        normalize(candidate) == normalize(expected),
        "Candidate has substantive differences; inspect CANDIDATE_DIFF.txt"
    )

    checks["Candidate content verified"] = True

    shutil.copy2(
        CANDIDATE,
        BACKUP / CANDIDATE.name
    )

    require(
        sha(CANDIDATE) ==
        sha(BACKUP / CANDIDATE.name),
        "Candidate backup failed"
    )

    checks["Candidate backup verified"] = True

    modified = True

    CANDIDATE.write_text(
        expected,
        encoding="utf-8"
    )

    require(
        CANDIDATE.read_text(
            encoding="utf-8-sig"
        ) == expected,
        "Candidate exact match failed"
    )

    checks["Candidate exact match verified"] = True

    require(
        sha(ROUTER) == router_before,
        "Production router changed"
    )

    checks["Production Backend unchanged"] = True

    require(
        sha(DB) == db_before,
        "Production SQLite changed"
    )

    checks["Production SQLite unchanged"] = True

    status = "PASS"

except Exception as exc:

    status = "FAIL"
    print("\nFAIL:", str(exc))

    if modified and candidate_before is not None:
        CANDIDATE.write_bytes(candidate_before)
        print("Candidate restored")

summary = {
    "stage": "FULL_AUDIT05B4B2C1_FIX01",
    "status": status,
    "checks": checks,
    "production_backend_unchanged":
        sha(ROUTER) == router_before,
    "production_sqlite_unchanged":
        sha(DB) == db_before,
    "production_migration_applied": False
}

(REPORT / "REPORT.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("\n=== VERIFICATION ===")

for name, ok in checks.items():
    print("PASS" if ok else "FAIL", "-", name)

print("\n" + "=" * 65)
print(
    f"FULL AUDIT 05.B.4.B.2.C.1 FIX01 "
    f"{status} {sum(checks.values())}/9"
)
print(
    "Production Backend unchanged:",
    summary["production_backend_unchanged"]
)
print(
    "Production SQLite unchanged:",
    summary["production_sqlite_unchanged"]
)
print("Production migration applied: False")
print("Backup:", BACKUP)
print("Report:", REPORT)
print("=" * 65)

sys.exit(0 if status == "PASS" else 1)
