import os
import sys
import json
import hashlib
import sqlite3

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(os.environ["EP_ROOT"])
BACKUP = Path(os.environ["EP_BACKUP"])
REPORT = Path(os.environ["EP_REPORT"])

print("===== RESTORE STABLE FIX.01 =====")

def extended(path):
    value = os.path.abspath(str(path))

    if os.name == "nt" and not value.startswith("\\\\?\\"):
        return Path("\\\\?\\" + value)

    return Path(value)

def sha256(path):
    h = hashlib.sha256()

    with open(extended(path), "rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)

    return h.hexdigest()

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )

def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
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

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

audit = read_json(
    REPORT / "RESTORE_STABLE_AUDIT.json"
)

manifest = read_json(
    BACKUP / "FILE_MANIFEST_SHA256.json"
)

expected_failures = {
    "Backup 04_Skill_Gap",
    "Backup 05_Recommendation"
}

actual_failures = {
    item["Name"]
    for item in audit["Tests"]
    if item["Status"] == "FAIL"
}

require(
    actual_failures == expected_failures,
    f"Unexpected failures: {actual_failures}"
)

print("\n[1/5] VERIFY OPTIONAL FOLDERS")

for folder in [
    "04_Skill_Gap",
    "05_Recommendation"
]:
    source = extended(ROOT / folder)

    require(
        source.is_dir(),
        f"Folder missing: {folder}"
    )

    eligible = []
    excluded = []

    for current, dirs, files in os.walk(source):
        skipped = [
            d for d in dirs if ignored(d)
        ]

        excluded.extend(skipped)

        dirs[:] = [
            d for d in dirs if not ignored(d)
        ]

        for name in dirs + files:
            path = Path(current) / name

            attributes = getattr(
                path.lstat(),
                "st_file_attributes",
                0
            )

            require(
                not (attributes & 0x400),
                f"Reparse point requires review: {path}"
            )

        for name in files:
            if ignored(name):
                excluded.append(name)
            else:
                eligible.append(
                    str(Path(current) / name)
                )

    require(
        not eligible,
        f"{folder} contains unbacked files: {eligible}"
    )

    print(
        f"WARN: {folder} - "
        f"No eligible files; "
        f"{len(excluded)} excluded cache entries"
    )

print("\n[2/5] VERIFY ORIGINAL MANIFEST")

require(
    len(manifest) == 662,
    f"Unexpected manifest count: {len(manifest)}"
)

errors = []

for relative, item in manifest.items():
    file = extended(BACKUP / relative)

    if not file.is_file():
        errors.append(relative)
        continue

    if sha256(file) != item["SHA256"]:
        errors.append(relative)

require(
    not errors,
    f"Backup verification errors: {errors}"
)

print("PASS: 662/662 original files")

print("\n[3/5] VERIFY SQLITE SNAPSHOT")

db_relative = "08_Database/edupath_k14.sqlite3"
db = BACKUP / db_relative

require(db.is_file(), "SQLite snapshot missing")

with sqlite3.connect(
    db.as_uri() + "?mode=ro",
    uri=True
) as conn:
    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchall()

require(
    integrity == [("ok",)],
    f"SQLite integrity error: {integrity}"
)

print("PASS: SQLite snapshot integrity")

print("\n[4/5] COMPLETE BACKUP MANIFEST")

for relative in [
    db_relative,
    "Environment/requirements_snapshot.txt"
]:
    file = BACKUP / relative

    require(
        file.is_file(),
        f"Missing backup artifact: {relative}"
    )

    manifest[relative] = {
        "SHA256": sha256(file),
        "Bytes": file.stat().st_size
    }

    print(f"PASS: SHA256 added - {relative}")

for relative, item in manifest.items():
    require(
        sha256(BACKUP / relative) == item["SHA256"],
        f"Final hash mismatch: {relative}"
    )

print("\n[5/5] FINALIZE CHECKPOINT")

for item in audit["Tests"]:
    if item["Name"] in expected_failures:
        item["Status"] = "WARN"
        item["Detail"] = (
            "Verified: no eligible files to back up"
        )

audit["Tests"].extend([
    {
        "Name": "FIX01 optional folder verification",
        "Status": "PASS",
        "Detail": "No unbacked eligible files"
    },
    {
        "Name": "FIX01 complete manifest verification",
        "Status": "PASS",
        "Detail": f"{len(manifest)} verified files"
    }
])

audit["Pass"] = sum(
    x["Status"] == "PASS"
    for x in audit["Tests"]
)

audit["Warn"] = sum(
    x["Status"] == "WARN"
    for x in audit["Tests"]
)

audit["Fail"] = sum(
    x["Status"] == "FAIL"
    for x in audit["Tests"]
)

audit["Total"] = len(audit["Tests"])
audit["Status"] = "PASS" if audit["Fail"] == 0 else "FAIL"
audit["VerifiedFiles"] = len(manifest)
audit["VerifiedBytes"] = sum(
    x["Bytes"] for x in manifest.values()
)

audit["FinalizedAt"] = datetime.now(
    timezone.utc
).isoformat()

audit["FixVersion"] = "RESTORE_STABLE_FIX01"
audit["SQLiteSnapshotIncludedInManifest"] = True
audit["EnvironmentInventoryIncludedInManifest"] = True

write_json(
    BACKUP / "FILE_MANIFEST_SHA256_FIX01.json",
    manifest
)

audit["ManifestFile"] = (
    "FILE_MANIFEST_SHA256_FIX01.json"
)

write_json(
    REPORT / "RESTORE_STABLE_FIX01_AUDIT.json",
    audit
)

write_json(
    BACKUP / "RESTORE_STABLE_FIX01_AUDIT.json",
    audit
)

require(
    audit["Fail"] == 0,
    "Checkpoint still contains failures"
)

write_json(
    BACKUP / "STABLE_CHECKPOINT.json",
    audit
)

print("\n===== FINAL REPORT =====")
print("PASS:", audit["Pass"])
print("WARN:", audit["Warn"])
print("FAIL:", audit["Fail"])
print("TOTAL:", audit["Total"])
print("Verified files:", len(manifest))
print("Backup:", BACKUP)
print("RESULT: PASS")
print("READY FOR V25.02.D")