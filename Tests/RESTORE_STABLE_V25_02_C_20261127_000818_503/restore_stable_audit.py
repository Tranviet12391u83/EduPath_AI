import os
import sys
import json
import hashlib
import shutil
import sqlite3
import subprocess
import urllib.request

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(os.environ["EP_ROOT"])
BACKUP = Path(os.environ["EP_BACKUP"])
REPORT = Path(os.environ["EP_REPORT"])

results = []
manifest = {}

def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    results.append({
        "Name": name,
        "Status": status,
        "Detail": str(detail)
    })
    print(f"{status}: {name} | {detail}", flush=True)
    return condition

def sha256(path):
    h = hashlib.sha256()

    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)

    return h.hexdigest()

def extended(path):
    value = os.path.abspath(str(path))

    if os.name == "nt" and not value.startswith("\\\\?\\"):
        return Path("\\\\?\\" + value)

    return Path(value)

def write_json(path, data):
    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

def ignored(name):
    return (
        name in {
            "__pycache__",
            ".ipynb_checkpoints",
            ".pytest_cache"
        }
        or name.endswith((".pyc", ".pyo"))
    )

def backup_file(source, relative):
    destination = extended(BACKUP / relative)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    before = sha256(source)
    shutil.copy2(source, destination)
    copied = sha256(destination)
    after = sha256(source)

    if not before == copied == after:
        raise RuntimeError(
            f"SHA256 mismatch: {relative}"
        )

    manifest[relative.as_posix()] = {
        "SHA256": copied,
        "Bytes": destination.stat().st_size
    }

def get_json(url):
    with urllib.request.urlopen(
        url, timeout=10
    ) as response:
        return json.load(response)

print("\n[1/7] PYTHON AND CHECKPOINT")

check(
    "Python version",
    sys.version_info[:3] == (3, 11, 7),
    sys.version.split()[0]
)

required = [
    "Start_EduPath_AI_EAUT.bat",
    "06_Backend/main.py",
    "06_Backend/edupath_launcher_v2.py",
    "06_Backend/eaut_unified_data_v25.py",
    "06_Backend/eaut_roadmap_input_v25.py",
    "06_Backend/eaut_unified_roadmap_engine_v25.py",
    "07_Frontend/eaut.html",
    "08_Database/edupath_k14.sqlite3"
]

for relative in required:
    check(
        relative,
        (ROOT / relative).is_file()
    )

launcher = ROOT / "Start_EduPath_AI_EAUT.bat"

if launcher.is_file():
    check(
        "Launcher V6",
        "Safe Launcher V6" in launcher.read_text(
            encoding="ascii",
            errors="replace"
        )
    )

print("\n[2/7] PROTECTED SOURCE BACKUP")

folders = [
    "00_Project_Definition",
    "01_Data",
    "02_Data_Analysis",
    "03_Machine_Learning",
    "03_ML",
    "03_Src",
    "04_Models",
    "04_Skill_Gap",
    "05_Recommendation",
    "06_Backend",
    "07_Frontend",
    "08_Deployment"
]

for folder in folders:
    source = extended(ROOT / folder)

    if not source.is_dir():
        print(f"INFO: Optional folder absent: {folder}")
        continue

    count = 0

    try:
        for current, dirs, files in os.walk(source):
            dirs[:] = [
                d for d in dirs
                if not ignored(d)
                and not os.path.islink(
                    os.path.join(current, d)
                )
                and not (
                    hasattr(os.path, "isjunction")
                    and os.path.isjunction(
                        os.path.join(current, d)
                    )
                )
            ]

            for name in files:
                if ignored(name):
                    continue

                file = Path(current) / name

                if file.is_symlink():
                    continue

                relative = (
                    Path(folder) /
                    file.relative_to(source)
                )

                backup_file(file, relative)
                count += 1

        check(
            f"Backup {folder}",
            count > 0,
            f"{count} verified files"
        )

    except Exception as error:
        check(f"Backup {folder}", False, error)

print("\n[3/7] LAUNCHER AND ENVIRONMENT")

for file in ROOT.glob("*.bat"):
    try:
        backup_file(file, Path(file.name))
        check(f"Backup {file.name}", True)
    except Exception as error:
        check(f"Backup {file.name}", False, error)

try:
    backup_file(
        ROOT / ".venv/pyvenv.cfg",
        Path("Environment/pyvenv.cfg")
    )

    packages = subprocess.check_output(
        [sys.executable, "-m", "pip", "freeze"],
        text=True,
        encoding="utf-8"
    )

    environment = BACKUP / "Environment"

    (environment / "requirements_snapshot.txt").write_text(
        packages,
        encoding="utf-8"
    )

    check("Python environment inventory", True)

except Exception as error:
    check("Python environment inventory", False, error)

print("\n[4/7] SQLITE CONSISTENT BACKUP")

database = ROOT / "08_Database/edupath_k14.sqlite3"
db_copy = BACKUP / "08_Database/edupath_k14.sqlite3"

try:
    db_copy.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    source_db = sqlite3.connect(
        database.as_uri() + "?mode=ro",
        uri=True,
        timeout=10
    )

    try:
        target_db = sqlite3.connect(db_copy)

        try:
            source_db.backup(target_db)

            integrity = target_db.execute(
                "PRAGMA integrity_check"
            ).fetchall()

        finally:
            target_db.close()

    finally:
        source_db.close()

    check(
        "SQLite snapshot integrity",
        integrity == [("ok",)],
        integrity
    )

except Exception as error:
    check("SQLite snapshot", False, error)

print("\n[5/7] LIVE SERVICE CHECK")

try:
    backend = get_json(
        "http://127.0.0.1:8000/openapi.json"
    )

    check(
        "Backend API inventory",
        len(backend.get("paths", {})) == 32,
        len(backend.get("paths", {}))
    )

    status = get_json(
        "http://127.0.0.1:5501/api/eaut/v25/status"
    )

    check(
        "V25 unified data",
        status.get("status") == "ready"
        and status.get("major_count") == 20
        and status.get("skill_rule_count") == 180
        and status.get("career_option_count") == 34,
        "20 majors / 180 rules / 34 careers"
    )

    with urllib.request.urlopen(
        "http://127.0.0.1:5501/eaut.html",
        timeout=10
    ) as response:
        html = response.read()

    check(
        "Live frontend matches source",
        hashlib.sha256(html).hexdigest()
        == sha256(ROOT / "07_Frontend/eaut.html")
    )

except Exception as error:
    check("Live service verification", False, error)

print("\n[6/7] VERIFY BACKUP MANIFEST")

errors = []

for relative, item in manifest.items():
    file = extended(BACKUP / relative)

    if (
        not file.is_file()
        or sha256(file) != item["SHA256"]
    ):
        errors.append(relative)

check(
    "Backup SHA256 verification",
    bool(manifest) and not errors,
    f"{len(manifest)} files / {len(errors)} errors"
)

write_json(
    BACKUP / "FILE_MANIFEST_SHA256.json",
    manifest
)

print("\n[7/7] FINAL REPORT")

passed = sum(
    r["Status"] == "PASS"
    for r in results
)

failed = sum(
    r["Status"] == "FAIL"
    for r in results
)

summary = {
    "Checkpoint": "V25.02.C",
    "Launcher": "V6",
    "CreatedAt": datetime.now(
        timezone.utc
    ).isoformat(),
    "Status": "PASS" if failed == 0 else "FAIL",
    "Pass": passed,
    "Fail": failed,
    "Total": len(results),
    "VerifiedFiles": len(manifest),
    "VerifiedBytes": sum(
        x["Bytes"] for x in manifest.values()
    ),
    "SourceFilesModified": False,
    "DatabaseOpenedReadOnly": True,
    "BrowserStorageIncluded": False,
    "VirtualEnvironmentIncluded": False,
    "BackupPath": str(BACKUP),
    "Tests": results
}

write_json(
    REPORT / "RESTORE_STABLE_AUDIT.json",
    summary
)

write_json(
    BACKUP / "RESTORE_STABLE_AUDIT.json",
    summary
)

if failed == 0:
    write_json(
        BACKUP / "STABLE_CHECKPOINT.json",
        summary
    )

print("\n===== FINAL REPORT =====")
print("PASS:", passed)
print("FAIL:", failed)
print("TOTAL:", len(results))
print("Verified files:", len(manifest))
print("Backup:", BACKUP)
print("Report:", REPORT)
print("RESULT:", summary["Status"])

sys.exit(0 if failed == 0 else 1)