import json
import hashlib
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parent

CHECKPOINT = ROOT / "Tests" / "V25_02_I1D_FIX01_20261202_000849_307"

DB = ROOT / "08_Database" / "edupath_k14.sqlite3"

MATRIX = json.loads(
    (CHECKPOINT / "GOAL_MATRIX.json").read_text(
        encoding="utf-8-sig"
    )
)

RAW = json.loads(
    (CHECKPOINT / "RAW_GOALS.json").read_text(
        encoding="utf-8-sig"
    )
)

RESULTS = []
CONTRACTS = {}

def save(name, data):
    (OUT / name).write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

def digest(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest().upper()

def db_state():
    result = {}
    for suffix in ("", "-wal", "-shm", "-journal"):
        path = Path(str(DB) + suffix)
        result[path.name] = (
            digest(path) if path.exists() else None
        )
    return result

def request(path, payload=None):
    data = None
    headers = {}

    if payload is not None:
        data = json.dumps(
            payload,
            ensure_ascii=False
        ).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers=headers
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            status = res.status
            text = res.read().decode("utf-8")

    except urllib.error.HTTPError as exc:
        status = exc.code
        text = exc.read().decode(
            "utf-8", errors="replace"
        )

    try:
        body = json.loads(text)
    except ValueError:
        body = {"raw": text}

    return status, body

def record(major, case, expected, actual, body):
    state = "PASS" if actual == expected else "FAIL"

    RESULTS.append({
        "major": major,
        "case": case,
        "expected": expected,
        "actual": actual,
        "status": state,
        "response": body
    })

    print(
        f"{state:4} | {major:15} | "
        f"{case:25} | {expected} -> {actual}"
    )

def warn(major, case, body):
    RESULTS.append({
        "major": major,
        "case": case,
        "status": "WARN",
        "response": body
    })
    print(f"WARN | {major:15} | {case}")

def find_score_candidates(obj):
    candidates = []

    if isinstance(obj, dict):
        for key, value in obj.items():

            if key.lower() in (
                "required_scores",
                "required_score_keys",
                "score_keys",
                "required_questions",
                "question_ids",
                "score_fields"
            ):
                if (
                    isinstance(value, list)
                    and value
                    and all(
                        isinstance(x, str)
                        for x in value
                    )
                ):
                    candidates.append({
                        x: 3 for x in value
                    })

            candidates.extend(
                find_score_candidates(value)
            )

    elif isinstance(obj, list):
        for item in obj:
            candidates.extend(
                find_score_candidates(item)
            )

    return candidates

VALIDATE = "/api/eaut/v25/roadmap/validate"

print("=" * 65)
print("V25.02.I.1.D.2.A - GOAL BEHAVIOR TEST")
print("=" * 65)

if not DB.is_file():
    raise RuntimeError("SQLite missing")

if len(MATRIX) != 20:
    raise RuntimeError("Expected 20 majors")

BEFORE = db_state()

print("SQLite BEFORE:", BEFORE[DB.name])
print()

try:
    for row in MATRIX:
        major = row["Major"]
        legacy = row["Engine"] == "LEGACY"

        print("\n---", major, "---")

        status, contract = request(
            "/api/eaut/v25/roadmap/contract/" + major
        )

        CONTRACTS[major] = contract

        if status != 200:
            record(
                major, "CONTRACT",
                200, status, contract
            )
            continue

        options = RAW[major]["First"]["goal_options"]

        goals = {
            key: values[0]
            for key, values in options.items()
            if values
        }

        if legacy and len(goals) != 3:
            warn(
                major,
                "INVALID_GOAL_METADATA",
                options
            )
            continue

        candidates = find_score_candidates(contract)
        candidates.append({})

        base = None
        baseline_body = None

        for scores in candidates:
            trial = {
                "major_id": major,
                "scores": scores,
                "duration_weeks": 8,
                "weekly_hours": 5,
                "goal_choices": goals
            }

            code, body = request(VALIDATE, trial)
            baseline_body = body

            if code == 200:
                base = trial
                break

        if base is None:
            warn(
                major,
                "BASELINE_NOT_ESTABLISHED",
                baseline_body
            )
            continue

        record(
            major,
            "VALID_BASELINE",
            200,
            200,
            baseline_body
        )

        cases = []

        missing = dict(base)
        missing.pop("goal_choices", None)

        cases.append((
            "MISSING_GOALS",
            missing,
            422 if legacy else 200
        ))

        cases.append((
            "NULL_GOALS",
            dict(base, goal_choices=None),
            422 if legacy else 200
        ))

        cases.append((
            "EMPTY_GOALS",
            dict(base, goal_choices={}),
            422 if legacy else 200
        ))

        if legacy:
            partial = dict(goals)
            partial.pop(next(iter(partial)))

            cases.append((
                "PARTIAL_GOALS",
                dict(base, goal_choices=partial),
                422
            ))

            invalid = dict(goals)
            invalid[next(iter(invalid))] = (
                "__INVALID_GOAL_VALUE__"
            )

            cases.append((
                "INVALID_GOAL_VALUE",
                dict(base, goal_choices=invalid),
                422
            ))

        unknown = dict(goals)
        unknown["__UNKNOWN_GROUP__"] = (
            "__INVALID_GOAL__"
        )

        cases.append((
            "UNKNOWN_GOAL_GROUP",
            dict(base, goal_choices=unknown),
            422
        ))

        for case, payload, expected in cases:
            actual, body = request(
                VALIDATE, payload
            )

            record(
                major,
                case,
                expected,
                actual,
                body
            )

finally:
    AFTER = db_state()
    unchanged = BEFORE == AFTER

    passed = sum(
        x["status"] == "PASS"
        for x in RESULTS
    )

    failed = sum(
        x["status"] == "FAIL"
        for x in RESULTS
    )

    warned = sum(
        x["status"] == "WARN"
        for x in RESULTS
    )

    covered = len({
        x["major"]
        for x in RESULTS
        if x["case"] == "VALID_BASELINE"
        and x["status"] == "PASS"
    })

    final = (
        "FAIL"
        if failed or not unchanged
        else "WARN"
        if warned or covered != 20
        else "PASS"
    )

    report = {
        "stage": "V25.02.I.1.D.2.A",
        "status": final,
        "majors_expected": 20,
        "majors_covered": covered,
        "pass": passed,
        "fail": failed,
        "warn": warned,
        "total": len(RESULTS),
        "sqlite_unchanged": unchanged,
        "sqlite_before": BEFORE,
        "sqlite_after": AFTER,
        "endpoint": VALIDATE
    }

    save("CONTRACTS.json", CONTRACTS)
    save("TEST_RESULTS.json", RESULTS)
    save("REPORT.json", report)

    print("\n" + "=" * 65)
    print("SUMMARY")
    print("=" * 65)
    print("Majors covered:", covered, "/ 20")
    print("PASS:", passed)
    print("FAIL:", failed)
    print("WARN:", warned)
    print("TOTAL:", len(RESULTS))
    print("SQLite unchanged:", unchanged)
    print("Report folder:", OUT)

    print(
        f"\nI.1.D.2.A {final} "
        f"{passed}/{len(RESULTS)}"
    )

    if final == "PASS":
        print("READY FOR I.1.D.2.B")

