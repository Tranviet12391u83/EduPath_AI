from pathlib import Path
import hashlib
import shutil
import json
import re
import sys
import subprocess

root = Path(r"D:\EduPath_AI")
front = root / "07_Frontend"
backup = Path(sys.argv[1])
report = Path(sys.argv[2])

db = root / "08_Database" / "edupath_k14.sqlite3"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def replace_once(text, old, new):
    require(
        text.count(old) == 1,
        "Missing or ambiguous patch anchor: " + old[:100]
    )
    return text.replace(old, new, 1)

files = [
    "js/eaut_roadmap_store_v25.js",
    "js/eaut_roadmap_page_v25.js",
    "js/eaut_roadmap_restore_v25.js",
    "js/eaut_roadmap_tasks_v25.js",
    "eaut.html"
]

event = "edupath:v25:roadmap-saved"
marker = "EP_PERSONAL_FIX01C1"

originals = {}
updated = {}
applied = []
checks = {}

print("=" * 65)
print("PERSONAL FIX 01.C.1 - EVENT DRIVEN ROADMAP")
print("=" * 65)

try:
    require(db.is_file(), "SQLite missing")
    db_before = sha(db)

    for name in files:
        path = front / name
        require(path.is_file(), "Missing: " + name)

        raw = path.read_bytes()
        originals[name] = raw

        text = raw.decode("utf-8-sig")
        require(marker not in text, "Patch already installed: " + name)

        updated[name] = text

    checks["source_files_found"] = True

    # 1. Emit only after successful explicit save.

    name = files[0]
    text = updated[name]

    text = replace_once(
        text,
        """            if (result.changed) saveCount++;

            return result;""",
        """            if (result.changed) saveCount++;

            // EP_PERSONAL_FIX01C1
            window.dispatchEvent(new CustomEvent(
                "edupath:v25:roadmap-saved"
            ));

            return result;"""
    )

    updated[name] = text
    checks["save_event_installed"] = True

    # 2. Roadmap Page subscription.

    name = files[1]
    text = updated[name]

    text = replace_once(
        text,
        '    window.addEventListener(EVENT, capture);',
        '''    window.addEventListener(EVENT, capture);

    // EP_PERSONAL_FIX01C1
    window.addEventListener(
        "edupath:v25:roadmap-saved", schedule
    );'''
    )

    text = replace_once(
        text,
        '            window.removeEventListener(EVENT, capture);',
        '''            window.removeEventListener(EVENT, capture);

            window.removeEventListener(
                "edupath:v25:roadmap-saved", schedule
            );'''
    )

    updated[name] = text
    checks["page_listener_installed"] = True

    # 3. Saved Roadmap Restore subscription.

    name = files[2]
    text = updated[name]

    text = replace_once(
        text,
        '    const timer = setInterval(schedule,500);',
        '''    // EP_PERSONAL_FIX01C1
    window.addEventListener(
        "edupath:v25:roadmap-saved",schedule
    );

    const timer = setInterval(schedule,500);'''
    )

    text = replace_once(
        text,
        '                clearInterval(timer);',
        '''                clearInterval(timer);

                window.removeEventListener(
                    "edupath:v25:roadmap-saved",schedule
                );'''
    )

    updated[name] = text
    checks["restore_listener_installed"] = True

    # 4. Roadmap Tasks subscription.

    name = files[3]
    text = updated[name]

    text = replace_once(
        text,
        '        "edupath:v25:roadmap-generated",',
        '''        "edupath:v25:roadmap-generated",
        "edupath:v25:roadmap-saved", // EP_PERSONAL_FIX01C1'''
    )

    updated[name] = text
    checks["tasks_listener_installed"] = True

    # 5. Cache busting for modified scripts.

    html = updated["eaut.html"]

    for name in files[:4]:
        pattern = (
            re.escape(name) +
            r'(?:\?[^"\'\s<>]*)?'
        )

        html, count = re.subn(
            pattern,
            lambda m: name + "?v=2502PF01C1",
            html
        )

        require(count == 1, "Invalid HTML reference: " + name)

    updated["eaut.html"] = html
    checks["cache_references_updated"] = True

    # 6. Preserve critical protections.

    store = updated[files[0]]

    for token in [
        "event.isTrusted",
        "window.confirm(",
        "navigator.locks.request(",
        "saveRevision.assert(expectedRevision)",
        "Fingerprint collision",
        "Storage verification failed",
        "Current record verification failed",
        "Storage rollback incomplete",
        "Saved roadmap changed in another tab"
    ]:
        require(token in store, "Protection missing: " + token)

    checks["security_guards_preserved"] = True

    # 7. Verified backup before writing.

    manifest = []

    for name in files:
        source = front / name
        target = backup / name

        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)

        require(
            sha(source) == sha(target),
            "Backup hash mismatch: " + name
        )

        manifest.append({
            "file": name,
            "sha256": sha(source)
        })

    (backup / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    checks["backup_verified"] = True

    # 8. JavaScript syntax validation if Node is available.

    node = shutil.which("node")

    if node:
        for name in files[:4]:
            temp = report / Path(name).name
            temp.write_text(updated[name], encoding="utf-8")

            result = subprocess.run(
                [node, "--check", str(temp)],
                capture_output=True,
                text=True
            )

            require(
                result.returncode == 0,
                "JavaScript syntax error: " + result.stderr
            )

        checks["javascript_syntax"] = True

    else:
        print("WARN - Node.js unavailable; browser syntax test required")

    # 9. Apply.

    for name in files:
        path = front / name

        require(
            path.read_bytes() == originals[name],
            "Source changed during installation: " + name
        )

        applied.append(name)

        encoding = (
            "utf-8-sig"
            if originals[name].startswith(b"\xef\xbb\xbf")
            else "utf-8"
        )

        text = updated[name]

        if b"\r\n" in originals[name]:
            text = text.replace("\n", "\r\n")

        path.write_bytes(text.encode(encoding))

        require(
            path.read_bytes() == text.encode(encoding),
            "Write verification failed: " + name
        )

    checks["patch_applied"] = True

    require(sha(db) == db_before, "SQLite hash changed")
    checks["sqlite_unchanged"] = True

    status = "PASS" if node else "WARN"

    result = {
        "stage": "PERSONAL_FIX01C1",
        "status": status,
        "checks": checks,
        "modified_files": files,
        "backup": str(backup),
        "sqlite_unchanged": True,
        "runtime_verified": False
    }

    (report / "REPORT.json").write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    print("\n=== VERIFICATION ===")

    for key, value in checks.items():
        print(("PASS" if value else "FAIL"), "-", key)

    print("\nModified files:", len(files))
    print("Backup:", backup)
    print("Report:", report)
    print("Runtime verified: False")

    print("\nPERSONAL FIX 01.C.1", status)
    print("READY FOR RUNTIME SPEED VERIFICATION")

except Exception as error:
    print("\nFAIL:", error)

    for name in reversed(applied):
        (front / name).write_bytes(originals[name])
        print("ROLLBACK:", name)

    print("PERSONAL FIX 01.C.1 FAIL")
    sys.exit(1)
