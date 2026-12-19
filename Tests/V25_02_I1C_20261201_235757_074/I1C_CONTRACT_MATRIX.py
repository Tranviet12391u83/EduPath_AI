import sys
import json
import sqlite3
import hashlib
import urllib.request
from pathlib import Path
from collections import Counter

VERSION = "25.02.I.1.C"

ROOT = Path(r"D:\EduPath_AI")
OUTPUT = Path(sys.argv[1])

BASE = (
    "http://127.0.0.1:5501"
    "/api/eaut/v25/roadmap"
)

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

DATA = ROOT / "01_Data" / "unified_v25"

REGISTRY = DATA / "UNIFIED_MAJOR_REGISTRY_V25.json"
RULES = DATA / "UNIFIED_SKILL_RULES_V25.json"
INDEX = DATA / "REPOSITORY_INDEX.json"

BACKEND = ROOT / "06_Backend"
FRONTEND = ROOT / "07_Frontend"

ROUTER = BACKEND / "eaut_unified_roadmap_router_v25.py"

BRIDGE = (
    FRONTEND / "js"
    / "eaut_assessment_bridge_v25.js"
)

HTML = FRONTEND / "eaut.html"
LAUNCHER = ROOT / "Start_EduPath_AI_EAUT.bat"

MAJORS = [
    "IT", "MECH", "AUTO", "THERMAL",
    "CONTROL", "ELECTRIC", "CIVIL",
    "FOOD", "FOOD_BUSINESS", "FOOD_NUTRITION",
    "BUSINESS", "MARKETING", "BANKING",
    "ACCOUNTING", "LAW", "ENGLISH",
    "HOTEL", "TOURISM", "PHARMACY", "NURSING"
]

EXPECTED = {
    major: f"EAUT{i:03d}"
    for i, major in enumerate(MAJORS, 1)
}

RESULTS = []
MATRIX = []
CONTRACTS = {}
DISCOVERY = {}
ALL_SKILLS = []
ERRORS = []

def check(name, ok, detail=""):

    RESULTS.append({
        "No": len(RESULTS) + 1,
        "Test": name,
        "Status": "PASS" if ok else "FAIL",
        "Detail": str(detail)
    })

    print(
        f"[{'PASS' if ok else 'FAIL'}] "
        f"{name} {detail}",
        flush=True
    )

def write_json(name, value):

    (OUTPUT / name).write_text(
        json.dumps(
            value,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

def digest(path):

    if not path.is_file():
        return None

    h = hashlib.sha256()

    with path.open("rb") as stream:

        for chunk in iter(
            lambda: stream.read(1048576), b""
        ):
            h.update(chunk)

    return h.hexdigest()

def snapshot_folder(folder):

    return {
        str(p.relative_to(ROOT)): digest(p)
        for p in folder.rglob("*")
        if p.is_file()
        and "__pycache__" not in p.parts
        and p.suffix.lower() in {
            ".py", ".js", ".css",
            ".html", ".json"
        }
    }

def snapshot():

    return {
        "Database": digest(DB),
        "WAL": digest(Path(str(DB) + "-wal")),
        "Journal": digest(Path(str(DB) + "-journal")),
        "Registry": digest(REGISTRY),
        "Rules": digest(RULES),
        "Index": digest(INDEX),
        "Launcher": digest(LAUNCHER),
        "Backend": snapshot_folder(BACKEND),
        "Frontend": snapshot_folder(FRONTEND)
    }

def get_json(path):

    request = urllib.request.Request(
        BASE + path,
        headers={
            "Accept": "application/json",
            "Cache-Control": "no-cache"
        },
        method="GET"
    )

    with urllib.request.urlopen(
        request,
        timeout=30
    ) as response:

        status = response.status

        payload = json.loads(
            response.read().decode("utf-8")
        )

        return status, payload

def normalize(name):

    return "".join(
        c for c in str(name).lower()
        if c.isalnum()
    )

def field(record, aliases):

    if not isinstance(record, dict):
        return None

    normalized = {
        normalize(k): v
        for k, v in record.items()
    }

    for alias in aliases:

        key = normalize(alias)

        if key in normalized:
            return normalized[key]

    return None

def text_value(value):

    return (
        isinstance(value, str)
        and bool(value.strip())
    )

def walk(node, path="$"):

    yield path, node

    if isinstance(node, dict):

        for key, value in node.items():

            yield from walk(
                value,
                f"{path}.{key}"
            )

    elif isinstance(node, list):

        for i, value in enumerate(node):

            yield from walk(
                value,
                f"{path}[{i}]"
            )

ID_FIELDS = [
    "skill_id",
    "skillId",
    "question_id",
    "questionId",
    "criterion_id",
    "criterionId",
    "field_id",
    "fieldId",
    "key",
    "id"
]

NAME_FIELDS = [
    "skill_name",
    "skillName",
    "question",
    "question_text",
    "questionText",
    "criterion",
    "label",
    "title",
    "name",
    "name_vi",
    "text"
]

def discover_skills(payload):

    candidates = []

    for path, node in walk(payload):

        if isinstance(node, list):

            if not node:
                continue

            if not all(
                isinstance(x, dict)
                for x in node
            ):
                continue

            rows = node

        elif isinstance(node, dict):

            if not node:
                continue

            if not all(
                isinstance(x, dict)
                for x in node.values()
            ):
                continue

            rows = []

            for key, value in node.items():

                item = dict(value)

                if field(item, ID_FIELDS) is None:
                    item["id"] = key

                rows.append(item)

        else:
            continue

        ids = [
            field(row, ID_FIELDS)
            for row in rows
        ]

        names = [
            field(row, NAME_FIELDS)
            for row in rows
        ]

        id_count = sum(
            text_value(x) for x in ids
        )

        name_count = sum(
            text_value(x) for x in names
        )

        if not id_count or not name_count:
            continue

        semantic = normalize(path)

        priority = (
            1 if any(
                token in semantic
                for token in [
                    "skill", "question",
                    "criterion", "assessment"
                ]
            ) else 0
        )

        score = (
            priority * 100
            + (40 if len(rows) == 9 else 0)
            + id_count
            + name_count
        )

        candidates.append({
            "Path": path,
            "Count": len(rows),
            "Score": score,
            "Rows": rows
        })

    candidates.sort(
        key=lambda x: -x["Score"]
    )

    return candidates

def discover_identity(payload, aliases):

    values = []

    for path, node in walk(payload):

        if not isinstance(node, dict):
            continue

        value = field(node, aliases)

        if text_value(value):
            values.append({
                "Path": path,
                "Value": value
            })

    return values

def discover_scale(payload):

    candidates = []

    for path, node in walk(payload):

        if not isinstance(node, dict):
            continue

        low = field(
            node,
            [
                "min_score", "score_min",
                "min_rating", "minimum",
                "min", "min_value"
            ]
        )

        high = field(
            node,
            [
                "max_score", "score_max",
                "max_rating", "maximum",
                "max", "max_value"
            ]
        )

        if low == 1 and high == 5:

            candidates.append({
                "Path": path,
                "Min": low,
                "Max": high
            })

        for key, value in node.items():

            if normalize(key) not in {
                "allowedvalues",
                "allowedscores",
                "scorevalues",
                "ratingscale",
                "scorescale",
                "scale",
                "options"
            }:
                continue

            if not isinstance(value, list):
                continue

            values = []

            for item in value:

                if isinstance(item, dict):

                    item = field(
                        item,
                        ["value", "score", "rating"]
                    )

                values.append(item)

            if values == [1, 2, 3, 4, 5]:

                candidates.append({
                    "Path": f"{path}.{key}",
                    "Values": values
                })

    return candidates

def inspect_major(major):

    start = len(RESULTS)

    status = None
    payload = None
    selected = None
    rows = []
    ids = []
    names = []
    scale = []
    candidates = []
    error = None

    try:

        status, payload = get_json(
            "/contract/" + major
        )

        CONTRACTS[major] = payload

        candidates = discover_skills(payload)

        if candidates:

            selected = candidates[0]
            rows = selected["Rows"]

        ids = [
            field(row, ID_FIELDS)
            for row in rows
        ]

        names = [
            field(row, NAME_FIELDS)
            for row in rows
        ]

        scale = discover_scale(payload)

    except Exception as exc:

        error = str(exc)

        ERRORS.append({
            "Major": major,
            "Error": error
        })

    major_identity = discover_identity(
        payload,
        ["major_id", "majorId", "major"]
    )

    code_identity = discover_identity(
        payload,
        ["program_code", "programCode"]
    )

    major_values = {
        item["Value"]
        for item in major_identity
    }

    code_values = {
        item["Value"]
        for item in code_identity
    }

    unique_ids = (
        len(ids) == 9
        and all(text_value(x) for x in ids)
        and len(set(ids)) == 9
    )

    valid_names = (
        len(names) == 9
        and all(text_value(x) for x in names)
    )

    check(
        f"{major} 01 HTTP contract",
        status == 200,
        status
    )

    check(
        f"{major} 02 JSON contract",
        isinstance(payload, dict)
    )

    check(
        f"{major} 03 Major identity",
        major_values == {major},
        sorted(major_values)
    )

    check(
        f"{major} 04 Program code",
        code_values == {EXPECTED[major]},
        sorted(code_values)
    )

    check(
        f"{major} 05 Assessment collection",
        selected is not None,
        selected["Path"] if selected else ""
    )

    check(
        f"{major} 06 Exactly nine criteria",
        len(rows) == 9,
        len(rows)
    )

    check(
        f"{major} 07 Criterion IDs present",
        len(ids) == 9
        and all(text_value(x) for x in ids)
    )

    check(
        f"{major} 08 Criterion IDs unique",
        unique_ids
    )

    check(
        f"{major} 09 Criterion labels present",
        valid_names
    )

    check(
        f"{major} 10 Rating scale 1-5",
        bool(scale)
    )

    for skill_id, name in zip(ids, names):

        ALL_SKILLS.append({
            "Major": major,
            "SkillId": skill_id,
            "Name": name
        })

    major_results = RESULTS[start:]

    passed = sum(
        item["Status"] == "PASS"
        for item in major_results
    )

    MATRIX.append({
        "Major": major,
        "ProgramCode": EXPECTED[major],
        "Criteria": len(rows),
        "UniqueCriteria": unique_ids,
        "ScaleVerified": bool(scale),
        "Pass": passed,
        "Total": 10,
        "Status": (
            "PASS" if passed == 10 else "FAIL"
        )
    })

    DISCOVERY[major] = {
        "SelectedPath": (
            selected["Path"]
            if selected else None
        ),
        "Candidates": [
            {
                "Path": item["Path"],
                "Count": item["Count"],
                "Score": item["Score"]
            }
            for item in candidates
        ],
        "MajorIdentity": major_identity,
        "ProgramCodeIdentity": code_identity,
        "ScaleCandidates": scale,
        "Error": error
    }

def integrity_check():

    connection = sqlite3.connect(
        DB.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=10
    )

    try:

        connection.execute(
            "PRAGMA query_only = ON"
        )

        return [
            row[0]
            for row in connection.execute(
                "PRAGMA integrity_check"
            )
        ]

    finally:

        connection.close()

print()
print(VERSION)
print("ASSESSMENT CONTRACT MATRIX")
print()

BEFORE = snapshot()

# A. Environment - 10

check("A01 Project root", ROOT.is_dir())
check("A02 Python environment", sys.version_info >= (3, 10))
check("A03 Database exists", DB.is_file())
check("A04 Registry exists", REGISTRY.is_file())
check("A05 Skill rules exist", RULES.is_file())
check("A06 Backend router exists", ROUTER.is_file())
check("A07 Assessment bridge exists", BRIDGE.is_file())
check("A08 Main HTML exists", HTML.is_file())

try:

    status, payload = get_json("/status")

    check(
        "A09 Backend status HTTP",
        status == 200
    )

except Exception as exc:

    check(
        "A09 Backend status HTTP",
        False,
        exc
    )

check(
    "A10 Expected catalog unique",
    len(EXPECTED) == 20
    and len(set(EXPECTED.values())) == 20
)

# B. 20 majors x 10 = 200

for major in MAJORS:

    print()
    print("==========", major, "==========")

    inspect_major(major)

# C. Global consistency - 10

valid_ids = [
    (row["Major"], row["SkillId"])
    for row in ALL_SKILLS
    if text_value(row["SkillId"])
]

counts = Counter(
    row["Major"]
    for row in ALL_SKILLS
)

check(
    "C01 All majors requested",
    len(MATRIX) == 20
)

check(
    "C02 All contracts received",
    len(CONTRACTS) == 20
)

check(
    "C03 All majors represented",
    set(counts) == set(MAJORS)
)

check(
    "C04 Exactly 180 criteria",
    len(ALL_SKILLS) == 180,
    len(ALL_SKILLS)
)

check(
    "C05 Nine criteria per major",
    all(
        counts.get(major) == 9
        for major in MAJORS
    )
)

check(
    "C06 Scoped criterion IDs unique",
    len(valid_ids) == 180
    and len(set(valid_ids)) == 180
)

check(
    "C07 All criterion labels present",
    len(ALL_SKILLS) == 180
    and all(
        text_value(row["Name"])
        for row in ALL_SKILLS
    )
)

check(
    "C08 All rating scales verified",
    len(MATRIX) == 20
    and all(
        row["ScaleVerified"]
        for row in MATRIX
    )
)

check(
    "C09 Legacy IT and THERMAL valid",
    all(
        any(
            row["Major"] == major
            and row["Status"] == "PASS"
            for row in MATRIX
        )
        for major in ["IT", "THERMAL"]
    )
)

check(
    "C10 All major contracts valid",
    len(MATRIX) == 20
    and all(
        row["Status"] == "PASS"
        for row in MATRIX
    )
)

# D. Protection - 10

try:

    integrity = integrity_check()

except Exception as exc:

    integrity = [str(exc)]

AFTER = snapshot()

check(
    "D01 SQLite integrity",
    integrity == ["ok"],
    integrity
)

check(
    "D02 Database SHA256 unchanged",
    BEFORE["Database"] is not None
    and BEFORE["Database"] == AFTER["Database"]
)

check(
    "D03 WAL unchanged",
    BEFORE["WAL"] == AFTER["WAL"]
)

check(
    "D04 Journal unchanged",
    BEFORE["Journal"] == AFTER["Journal"]
)

for number, key in [
    ("05", "Registry"),
    ("06", "Rules"),
    ("07", "Index"),
    ("08", "Backend"),
    ("09", "Frontend"),
    ("10", "Launcher")
]:

    check(
        f"D{number} {key} unchanged",
        BEFORE[key] is not None
        and BEFORE[key] == AFTER[key]
    )

PASSED = sum(
    row["Status"] == "PASS"
    for row in RESULTS
)

FAILED = sum(
    row["Status"] == "FAIL"
    for row in RESULTS
)

OK = (
    PASSED == 230
    and FAILED == 0
    and len(RESULTS) == 230
    and BEFORE == AFTER
    and not ERRORS
)

REPORT = {
    "Version": VERSION,

    "Status": "PASS" if OK else "FAIL",

    "Pass": PASSED,
    "Warn": 0,
    "Fail": FAILED,
    "Skipped": 230 - len(RESULTS),
    "Total": 230,

    "ExpectedMajors": 20,
    "ContractsReceived": len(CONTRACTS),

    "MajorContractsPassed": sum(
        row["Status"] == "PASS"
        for row in MATRIX
    ),

    "ExpectedCriteria": 180,
    "DiscoveredCriteria": len(ALL_SKILLS),

    "UniqueScopedCriteria": len(
        set(valid_ids)
    ),

    "RatingScalesVerified": sum(
        row["ScaleVerified"]
        for row in MATRIX
    ),

    "DatabaseUnchanged": all(
        BEFORE[key] == AFTER[key]
        for key in [
            "Database", "WAL", "Journal"
        ]
    ),

    "SourceUnchanged": all(
        BEFORE[key] == AFTER[key]
        for key in [
            "Registry", "Rules", "Index",
            "Backend", "Frontend", "Launcher"
        ]
    ),

    "DatabaseWriteRequested": False,
    "ProductionSourceWriteRequested": False,
    "BrowserStorageAccessed": False,
    "RoadmapGenerationRequested": False,

    "AssessmentValidationPOSTTested": False,
    "FrontendAssessmentUITested": False,
    "SkillRulesSemanticMappingVerified": False,

    "Errors": ERRORS,

    "FailedTests": [
        row for row in RESULTS
        if row["Status"] == "FAIL"
    ],

    "Output": str(OUTPUT),
    "ReadyForI1D": OK
}

ARTIFACTS = {
    "REPORT.json": REPORT,
    "TEST_RESULTS.json": RESULTS,
    "CONTRACT_MATRIX.json": MATRIX,
    "RAW_CONTRACTS.json": CONTRACTS,
    "SCHEMA_DISCOVERY.json": DISCOVERY,
    "ASSESSMENT_CRITERIA.json": ALL_SKILLS
}

for name, value in ARTIFACTS.items():

    write_json(name, value)

print()
print("========== CONTRACT MATRIX ==========")

for row in MATRIX:

    print(
        f"{row['Major']:<18} "
        f"Criteria={row['Criteria']:<3} "
        f"PASS={row['Pass']}/10 "
        f"{row['Status']}"
    )

print()
print("========== FINAL REPORT ==========")

print(json.dumps(
    REPORT,
    ensure_ascii=True,
    indent=2
))

print()

if OK:

    print("I.1.C PASS 230/230")
    print("ASSESSMENT CONTRACT MATRIX COMPLETED")
    print("READY FOR I.1.D")

else:

    print("I.1.C CONTRACT MATRIX FAIL")
    print("Review schema discovery and failed tests")

sys.exit(0 if OK else 1)