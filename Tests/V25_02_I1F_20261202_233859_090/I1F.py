import json
import hashlib
import shutil
import sys
import os

from pathlib import Path
from datetime import datetime

ROOT = Path(r"D:\EduPath_AI")
TESTS = ROOT / "Tests"
OUT = Path(__file__).resolve().parent
BACKUP = Path(sys.argv[1])

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

EXPECTED_HASH = (
    "EF56505F573CCB80F8AB3DBEB105E02599"
    "CD4749AF56D7CD97C2C1DC28B3D790"
)

CHECKPOINTS = [
    (
        "Goal Metadata",
        "V25_02_I1D_FIX01_20261202_000849_307",
        None,
        260
    ),
    (
        "Validate Behavior",
        "V25_02_I1D2A_FIX02_20261202_001925_414",
        "pass",
        104
    ),
    (
        "Generate Behavior",
        "V25_02_I1D2B_20261202_002018_889",
        "pass",
        144
    ),
    (
        "Generate Verification",
        "V25_02_I1D2B_FIX01_20261202_002110_729",
        "verification_pass",
        12
    ),
    (
        "Roadmap Output",
        "V25_02_I1D2C_20261202_002233_746",
        "checks_pass",
        2110
    ),
    (
        "Catalog Acceptance",
        "V25_02_I1E_FIX01_20261202_233743_531",
        "tests_pass",
        140
    )
]

REQUIRED_DIRS = [
    "01_Data",
    "03_Src",
    "04_Models",
    "06_Backend",
    "07_Frontend",
    "08_Database"
]

OPTIONAL_DIRS = [
    "00_Project_Definition",
    "02_Data_Analysis",
    "03_Machine_Learning",
    "03_ML",
    "04_Skill_Gap",
    "05_Recommendation",
    "06_Demo",
    "08_Deployment",
    "09_Documentation",
    "10_Presentation"
]

EXCLUDED_DIRS = {
    "__pycache__",
    ".venv",
    ".git",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache"
}

EXCLUDED_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".tmp",
    ".log"
}

CHECKS = {}
MANIFEST = []
WARNINGS = []

def load(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def save(path, data):
    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

def digest(path):

    sha = hashlib.sha256()

    with path.open("rb") as f:

        for block in iter(
            lambda: f.read(1024 * 1024),
            b""
        ):
            sha.update(block)

    return sha.hexdigest().upper()

def check(name, condition):

    CHECKS[name] = bool(condition)

    print(
        ("PASS" if condition else "FAIL"),
        "-", name
    )

def db_state():

    state = {}

    for suffix in ("", "-wal", "-shm", "-journal"):

        path = Path(str(DB) + suffix)

        state[path.name] = (
            digest(path)
            if path.exists() else None
        )

    return state

print("\n=== PHASE 1: CHECKPOINT VALIDATION ===")

checkpoint_reports = {}

for name, folder, field, expected in CHECKPOINTS:

    path = TESTS / folder / "REPORT.json"

    if not path.is_file():

        check(name, False)
        continue

    report = load(path)

    checkpoint_reports[name] = report

    if field is None:

        candidates = [
            report.get(key)
            for key in (
                "pass",
                "passed",
                "tests_pass",
                "checks_pass",
                "total_pass"
            )
        ]

        count_ok = expected in candidates

        if not count_ok:

            result_path = (
                path.parent / "TEST_RESULTS.json"
            )

            if result_path.is_file():

                rows = load(result_path)

                count_ok = (
                    isinstance(rows, list)
                    and len(rows) == expected
                    and all(
                        isinstance(x, dict)
                        and str(
                            x.get(
                                "status",
                                x.get("Status", "")
                            )
                        ).upper() == "PASS"
                        for x in rows
                    )
                )

    else:

        count_ok = report.get(field) == expected

    valid = (
        str(
            report.get(
                "status",
                report.get("Status", "")
            )
        ).upper() == "PASS"
        and count_ok
    )

    check(
        f"{name} {expected}/{expected}",
        valid
    )

acceptance = checkpoint_reports.get(
    "Catalog Acceptance", {}
)

check(
    "Catalog verification 12/12",
    acceptance.get("verification_pass") == 12
    and acceptance.get("verification_total") == 12
)

check(
    "20 majors accepted",
    acceptance.get("majors_accepted") == 20
)

check(
    "6 goal groups and 34 options",
    acceptance.get("goal_groups") == 6
    and acceptance.get("goal_options") == 34
)

check(
    "60 roadmaps accepted",
    checkpoint_reports.get(
        "Roadmap Output", {}
    ).get("roadmaps_pass") == 60
)

before = db_state()

check(
    "SQLite baseline preserved",
    before.get(DB.name) == EXPECTED_HASH
    and before == acceptance.get("sqlite_after")
)

check(
    "No active SQLite sidecar files",
    all(
        before.get(DB.name + suffix) is None
        for suffix in (
            "-wal",
            "-shm",
            "-journal"
        )
    )
)

print("\n=== PHASE 2: SOURCE INVENTORY ===")

for name in REQUIRED_DIRS:

    check(
        f"Required directory {name}",
        (ROOT / name).is_dir()
    )

if not all(CHECKS.values()):

    save(
        OUT / "REPORT.json",
        {
            "stage": "V25.02.I.1.F",
            "status": "FAIL",
            "checks": CHECKS
        }
    )

    print("FAIL - Pre-backup validation")
    sys.exit(1)

sources = {}

def add_file(path):

    if path.is_symlink():
        WARNINGS.append(
            f"Skipped symlink: {path}"
        )
        return

    if path.suffix.lower() in EXCLUDED_SUFFIXES:
        return

    relative = path.relative_to(ROOT)

    sources[str(relative)] = path

def collect(folder):

    for current, dirs, files in os.walk(folder):

        current = Path(current)

        dirs[:] = [
            d for d in dirs
            if d not in EXCLUDED_DIRS
            and not (current / d).is_symlink()
        ]

        for name in files:

            path = current / name

            if path.is_file():
                add_file(path)

for name in REQUIRED_DIRS + OPTIONAL_DIRS:

    folder = ROOT / name

    if folder.is_dir():

        count_before = len(sources)

        collect(folder)

        print(
            f"PASS | {name:25} | "
            f"{len(sources)-count_before} files"
        )

    else:

        WARNINGS.append(
            f"Optional directory absent: {name}"
        )

for _, folder, _, _ in CHECKPOINTS:

    collect(TESTS / folder)

for path in ROOT.iterdir():

    if path.is_file():
        add_file(path)

source_bytes = sum(
    path.stat().st_size
    for path in sources.values()
)

free_bytes = shutil.disk_usage(BACKUP).free

print("\nSource files:", len(sources))
print("Source bytes:", source_bytes)
print("Free bytes:", free_bytes)

check(
    "Source inventory nonempty",
    len(sources) > 0
)

check(
    "Sufficient backup disk space",
    free_bytes > source_bytes + 100 * 1024 * 1024
)

if not all(CHECKS.values()):

    save(
        OUT / "REPORT.json",
        {
            "stage": "V25.02.I.1.F",
            "status": "FAIL",
            "checks": CHECKS
        }
    )

    sys.exit(1)

print("\n=== PHASE 3: STABLE BACKUP ===")

payload = BACKUP / "PROJECT_SNAPSHOT"

copy_failures = []

for index, (relative, source) in enumerate(
    sorted(sources.items()),
    start=1
):

    destination = payload / relative

    try:

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        original_hash = digest(source)

        shutil.copy2(
            source,
            destination
        )

        backup_hash = digest(destination)

        current_hash = digest(source)

        verified = (
            original_hash
            == backup_hash
            == current_hash
        )

        MANIFEST.append({
            "path": relative,
            "size": destination.stat().st_size,
            "sha256": backup_hash,
            "verified": verified
        })

        if not verified:

            copy_failures.append({
                "path": relative,
                "error": "SHA256 mismatch"
            })

    except Exception as exc:

        copy_failures.append({
            "path": relative,
            "error": str(exc)
        })

    if index % 100 == 0:

        print(
            f"Backup progress: "
            f"{index}/{len(sources)}"
        )

print("\n=== PHASE 4: INTEGRITY VERIFICATION ===")

verified_count = sum(
    x["verified"] for x in MANIFEST
)

check(
    "All source files copied",
    len(MANIFEST) == len(sources)
)

check(
    "All backup SHA256 hashes match",
    verified_count == len(sources)
)

check(
    "No copy failures",
    len(copy_failures) == 0
)

source_changes = []

for item in MANIFEST:

    path = ROOT / item["path"]

    if (
        not path.is_file()
        or digest(path) != item["sha256"]
    ):

        source_changes.append(
            item["path"]
        )

check(
    "Source files unchanged after backup",
    len(source_changes) == 0
)

backup_db = (
    payload
    / "08_Database"
    / DB.name
)

check(
    "SQLite backup exists",
    backup_db.is_file()
)

check(
    "SQLite backup SHA256 verified",
    backup_db.is_file()
    and digest(backup_db) == EXPECTED_HASH
)

after = db_state()

check(
    "Original SQLite unchanged",
    before == after
)

check(
    "Frontend backup present",
    (payload / "07_Frontend").is_dir()
)

check(
    "Backend backup present",
    (payload / "06_Backend").is_dir()
)

check(
    "AI models backup present",
    (payload / "04_Models").is_dir()
)

check(
    "All checkpoint reports backed up",
    all(
        (
            payload / "Tests"
            / folder / "REPORT.json"
        ).is_file()
        for _, folder, _, _ in CHECKPOINTS
    )
)

passed = sum(CHECKS.values())
total = len(CHECKS)

final = (
    "PASS"
    if passed == total
    else "FAIL"
)

report = {
    "stage": "V25.02.I.1.F",
    "status": final,
    "created_at": datetime.now().isoformat(),
    "majors_accepted": 20,
    "roadmaps_accepted": 60,
    "prior_checks_pass": 2782,
    "files_expected": len(sources),
    "files_copied": len(MANIFEST),
    "files_sha256_verified": verified_count,
    "backup_bytes": sum(
        x["size"] for x in MANIFEST
    ),
    "verification_pass": passed,
    "verification_total": total,
    "sqlite_unchanged": before == after,
    "sqlite_before": before,
    "sqlite_after": after,
    "source_changes": source_changes,
    "copy_failures": copy_failures,
    "warnings": WARNINGS,
    "checks": CHECKS,
    "backup_path": str(BACKUP),
    "backup_type": "PROJECT_SOURCE_SNAPSHOT",
    "runtime_environment_included": False,
    "api_calls": 0
}

save(
    BACKUP / "MANIFEST.json",
    MANIFEST
)

save(
    BACKUP / "CHECKPOINT.json",
    report
)

save(
    OUT / "REPORT.json",
    report
)

save(
    OUT / "COPY_FAILURES.json",
    copy_failures
)

print("\n" + "=" * 65)
print("FINAL STABLE CHECKPOINT SUMMARY")
print("=" * 65)

print("Majors accepted: 20/20")
print("Roadmaps accepted: 60/60")
print("Prior checks PASS: 2782")
print("Files expected:", len(sources))
print("Files copied:", len(MANIFEST))
print("SHA256 verified:", verified_count)
print("Copy failures:", len(copy_failures))
print("Source changes:", len(source_changes))
print("SQLite unchanged:", before == after)
print("Warnings:", len(WARNINGS))
print(f"Final verification: {passed}/{total}")
print("Backup folder:", BACKUP)
print("Report folder:", OUT)

if WARNINGS:

    print("\n=== WARNINGS ===")

    for warning in WARNINGS:
        print("WARN -", warning)

if final == "PASS":

    print("\nI.1.F PASS")
    print("V25.02.I.1 COMPLETED")
    print("STABLE CHECKPOINT CREATED")
    print("READY FOR V25.02.I.2")

else:

    print("\nI.1.F FAIL")
    print("REVIEW REPORT.json")

sys.exit(0 if final == "PASS" else 1)

