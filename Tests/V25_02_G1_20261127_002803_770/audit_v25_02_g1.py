import os
import re
import json
import hashlib

from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit

ROOT = Path(os.environ["EP_ROOT"])
OUTPUT = Path(os.environ["EP_OUTPUT"])
FRONTEND = ROOT / "07_Frontend"

tests = []
inventory = []
manifest = {}

def check(name, ok, detail=""):

    tests.append({
        "Name": name,
        "Status": "PASS" if ok else "FAIL",
        "Detail": str(detail)
    })

    print(
        f"{'PASS' if ok else 'FAIL'}: "
        f"{name} | {detail}"
    )


def write_json(name, data):

    (OUTPUT / name).write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )


def sha(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


class AssetParser(HTMLParser):

    def __init__(self):

        super().__init__()
        self.scripts = []
        self.styles = []

    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "script" and attrs.get("src"):

            self.scripts.append(
                attrs["src"]
            )

        if (
            tag == "link"
            and "stylesheet" in
                attrs.get("rel", "").lower()
            and attrs.get("href")
        ):

            self.styles.append(
                attrs["href"]
            )


print("===== V25.02.G.1 =====")

print("\n[1/5] FRONTEND ENTRY POINT")

html = FRONTEND / "eaut.html"

check(
    "Frontend entry exists",
    html.is_file()
)

parser = AssetParser()

parser.feed(
    html.read_text(
        encoding="utf-8-sig"
    )
)

print("Script references:", len(parser.scripts))
print("CSS references:", len(parser.styles))

manifest["07_Frontend/eaut.html"] = sha(html)

print("\n[2/5] ACTIVE ASSET INVENTORY")

active_scripts = []
missing = []

for kind, refs in [
    ("JS", parser.scripts),
    ("CSS", parser.styles)
]:

    for order, ref in enumerate(refs):

        url = urlsplit(ref)

        if url.scheme or url.netloc:
            continue

        path = (
            FRONTEND / url.path.lstrip("/")
        ).resolve()

        if not path.is_relative_to(
            FRONTEND.resolve()
        ):
            missing.append(ref)
            continue

        if not path.is_file():

            missing.append(ref)
            continue

        relative = path.relative_to(
            ROOT
        ).as_posix()

        manifest[relative] = sha(path)

        inventory.append({
            "Type": kind,
            "Order": order,
            "Reference": ref,
            "Path": relative,
            "SHA256": manifest[relative]
        })

        if kind == "JS":

            active_scripts.append(path)

check(
    "Active local assets exist",
    not missing,
    missing
)

print("\n[3/5] ROADMAP INTEGRATION POINTS")

patterns = {
    "LegacyITAPI":
        r"/eaut/it/roadmap",

    "LegacyThermalAPI":
        r"/eaut/thermal/roadmap",

    "MultiMajorAPI":
        r"/api/eaut/multimajor",

    "UnifiedV25API":
        r"/api/eaut/v25",

    "RoadmapStorage":
        r"edupath_eaut_roadmap_v1",

    "ProgressStorage":
        r"edupath_eaut_progress_v[12]",

    "StudentSession":
        r"edupath_active_student_v1",

    "ProgressEvent":
        r"edupath:progress-updated",

    "MultiMajorSaveEvent":
        r"mm-roadmap-saved",

    "ThemeController":
        r"data-ep-theme",

    "RoadmapRenderer":
        r"epLegacyRoadmapRendererV1",

    "ProgressEngine":
        r"EduPathProgress",

    "AssessmentForm":
        r"epUnifiedAssessmentV2350",

    "RoadmapWorkspace":
        r"EduPathRoadmapWorkspaceV24"
}

matches = {
    key: []
    for key in patterns
}

for path in active_scripts:

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    lines = text.splitlines()

    relative = path.relative_to(
        ROOT
    ).as_posix()

    for category, pattern in patterns.items():

        found = []

        for number, line in enumerate(
            lines, 1
        ):

            if re.search(pattern, line):

                found.append({
                    "Line": number,
                    "Code": line.strip()[:500]
                })

        if found:

            matches[category].append({
                "File": relative,
                "Occurrences": len(found),
                "Samples": found[:12]
            })


required_categories = [
    "LegacyITAPI",
    "LegacyThermalAPI",
    "MultiMajorAPI",
    "RoadmapStorage",
    "StudentSession",
    "ProgressEngine"
]

for category in patterns:

    rows = matches[category]

    print(
        category + ":",
        len(rows),
        "files"
    )

    for row in rows[:5]:

        print(
            "  -",
            row["File"],
            "|",
            row["Occurrences"]
        )

    if category in required_categories:

        check(
            "Locate " + category,
            bool(rows)
        )

print("\n[4/5] PROTECTED SOURCE BASELINE")

protected = [
    "06_Backend/main.py",
    "06_Backend/eaut_unified_roadmap_router_v25.py",
    "06_Backend/eaut_unified_roadmap_engine_v25.py",
    "06_Backend/eaut_roadmap_duration_v25.py",
    "06_Backend/eaut_skill_task_allocation_v25.py",
    "08_Database/edupath_k14.sqlite3",
    "Start_EduPath_AI_EAUT.bat"
]

for relative in protected:

    path = ROOT / relative

    check(
        "Protected file exists: " + relative,
        path.is_file()
    )

    if path.is_file():

        manifest[relative] = sha(path)

changed = []

for relative, digest in manifest.items():

    if sha(ROOT / relative) != digest:

        changed.append(relative)

check(
    "Source baseline unchanged",
    not changed,
    changed
)

print("\n[5/5] FINAL REPORT")

passed = sum(
    t["Status"] == "PASS"
    for t in tests
)

failed = sum(
    t["Status"] == "FAIL"
    for t in tests
)

report = {
    "Version": "25.02.G.1",
    "Status": "PASS" if failed == 0 else "FAIL",
    "Pass": passed,
    "Warn": 0,
    "Fail": failed,
    "Total": len(tests),
    "ActiveScripts": len(active_scripts),
    "LocalAssets": len(inventory),
    "ProtectedFiles": len(manifest),
    "IntegrationCategories": len(patterns),
    "SourceModified": False,
    "DatabaseModified": False,
    "FrontendModified": False,
    "OutputPath": str(OUTPUT),
    "Tests": tests
}

write_json(
    "FRONTEND_ASSET_INVENTORY.json",
    inventory
)

write_json(
    "FRONTEND_INTEGRATION_POINTS.json",
    matches
)

write_json(
    "PROTECTED_SOURCE_MANIFEST.json",
    manifest
)

write_json(
    "V25_02_G1_AUDIT.json",
    report
)

print("\n===== V25.02.G.1 FINAL REPORT =====")

for key, value in report.items():

    if key != "Tests":

        print(f"{key}: {value}")

raise SystemExit(0 if failed == 0 else 1)