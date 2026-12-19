import os
import sys
import json
import hashlib

from pathlib import Path

import httpx

ROOT = Path(os.environ["EP_ROOT"])
OUTPUT = Path(os.environ["EP_OUTPUT"])
PREVIOUS = Path(os.environ["EP_PREVIOUS"])
BACKUP = Path(os.environ["EP_BACKUP"])

BACKEND = "http://127.0.0.1:8000"
PROXY = "http://127.0.0.1:5501"

PREFIX = "/api/eaut/v25/roadmap"

tests = []
matrix = []

def check(name, ok, detail=""):

    tests.append({
        "Name": name,
        "Status": "PASS" if ok else "FAIL",
        "Detail": str(detail)
    })

    print(
        f"{'PASS' if ok else 'FAIL'}: "
        f"{name} | {detail}",
        flush=True
    )

    return bool(ok)


def require(ok, message):

    if not ok:
        raise RuntimeError(message)


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def write_json(path, data):

    path.write_text(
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


print("===== V25.02.F.LIVE =====")

client = httpx.Client(
    timeout=30,
    trust_env=False
)

verified_majors = set()
generated = 0

try:

    print("\n[1/6] SOURCE CHECKPOINT")

    audit = read_json(
        PREVIOUS / "V25_02_F_AUDIT.json"
    )

    require(
        audit["Status"] == "PASS"
        and audit["Fail"] == 0
        and audit["RouterInstalled"],
        "Source checkpoint not verified"
    )

    check(
        "Source installation checkpoint",
        True,
        audit["Pass"]
    )

    expected = read_json(
        PREVIOUS / "OPENAPI_AFTER.json"
    )

    backup_state = read_json(
        BACKUP / "BACKUP_STATE.json"
    )

    print("\n[2/6] LIVE BACKEND")

    response = client.get(
        BACKEND + "/openapi.json"
    )

    require(
        response.status_code == 200,
        "Live OpenAPI unavailable"
    )

    live = response.json()

    paths = live["paths"]

    new_paths = [
        path for path in paths
        if path.startswith(PREFIX + "/")
    ]

    check(
        "Total API paths",
        len(paths) == 38,
        len(paths)
    )

    check(
        "New roadmap API paths",
        len(new_paths) == 6,
        len(new_paths)
    )

    check(
        "Existing API paths",
        len(paths) - len(new_paths) == 32
    )


    def normalize(value, document, active=()):

        if isinstance(value, list):

            return [
                normalize(v, document, active)
                for v in value
            ]

        if not isinstance(value, dict):
            return value

        if "$ref" in value:

            ref = value["$ref"]

            if not ref.startswith("#/"):
                raise ValueError(
                    "Unsupported reference: " + ref
                )

            if ref in active:

                return {
                    "recursive_depth":
                        len(active) - active.index(ref),
                    "siblings": {
                        k: normalize(v, document, active)
                        for k, v in value.items()
                        if k != "$ref"
                    }
                }

            target = document

            for part in ref[2:].split("/"):

                key = part.replace(
                    "~1", "/"
                ).replace(
                    "~0", "~"
                )

                if isinstance(target, list):
                    target = target[int(key)]
                else:
                    target = target[key]

            return {
                "resolved": normalize(
                    target,
                    document,
                    active + (ref,)
                ),
                "siblings": {
                    k: normalize(v, document, active)
                    for k, v in value.items()
                    if k != "$ref"
                }
            }

        return {
            k: normalize(v, document, active)
            for k, v in value.items()
        }

    expected_paths = expected["paths"]
    live_paths = live["paths"]

    raw_changed = []
    semantic_changed = []

    for path in sorted(
        set(expected_paths) | set(live_paths)
    ):

        old_path = expected_paths.get(path)
        new_path = live_paths.get(path)

        if old_path != new_path:
            raw_changed.append(path)

        if normalize(
            old_path, expected
        ) != normalize(
            new_path, live
        ):
            semantic_changed.append(path)

    global_equal = {
        k: v for k, v in expected.items()
        if k not in {"paths", "components"}
    } == {
        k: v for k, v in live.items()
        if k not in {"paths", "components"}
    }

    security_equal = (
        expected.get("components", {})
            .get("securitySchemes", {})
        ==
        live.get("components", {})
            .get("securitySchemes", {})
    )

    comparison = {
        "ExpectedPaths": len(expected_paths),
        "LivePaths": len(live_paths),
        "RawChangedPaths": len(raw_changed),
        "SemanticChangedPaths": len(semantic_changed),
        "GlobalMetadataEqual": global_equal,
        "SecuritySchemesEqual": security_equal,
        "RawDifferences": raw_changed,
        "SemanticDifferences": semantic_changed
    }

    write_json(
        OUTPUT / "LIVE_OPENAPI_COMPARISON_FIX03.json",
        comparison
    )

    check(
        "Live OpenAPI semantic equivalence",
        len(expected_paths) == 38
        and len(live_paths) == 38
        and not semantic_changed
        and global_equal
        and security_equal,
        comparison
    )

    write_json(
        OUTPUT / "LIVE_OPENAPI.json",
        live
    )

    require(
        len(paths) == 38
        and len(new_paths) == 6,
        "Backend still running old version"
    )

    print("\n[3/6] BACKEND AND PROXY")

    for name, base in [
        ("Backend", BACKEND),
        ("Frontend Proxy", PROXY)
    ]:

        response = client.get(
            base + PREFIX + "/status"
        )

        data = (
            response.json()
            if response.status_code == 200
            else {}
        )

        check(
            name + " roadmap status",
            response.status_code == 200
            and data.get("status") == "ready"
            and data.get("version") == "25.02.F"
            and data.get("major_count") == 20,
            response.status_code
        )

        response = client.get(
            base + PREFIX + "/majors"
        )

        check(
            name + " roadmap majors",
            response.status_code == 200
            and response.json().get("total") == 20
        )

        response = client.get(
            base + "/api/eaut/v25/status"
        )

        data = (
            response.json()
            if response.status_code == 200
            else {}
        )

        check(
            name + " existing unified data",
            response.status_code == 200
            and data.get("major_count") == 20
            and data.get("skill_rule_count") == 180
            and data.get("career_option_count") == 34
        )

        response = client.get(
            base + "/api/eaut/programs"
        )

        check(
            name + " existing programs",
            response.status_code == 200
            and response.json().get("total") == 20
        )

    print("\n[4/6] LIVE ALL-MAJOR MATRIX")

    majors = [
        "IT", "MECH", "AUTO", "THERMAL",
        "CONTROL", "ELECTRIC", "CIVIL",
        "FOOD", "FOOD_BUSINESS",
        "FOOD_NUTRITION", "BUSINESS",
        "MARKETING", "BANKING", "ACCOUNTING",
        "LAW", "ENGLISH", "HOTEL",
        "TOURISM", "PHARMACY", "NURSING"
    ]

    for major in majors:

        start = len(tests)

        try:

            contract_response = client.get(
                BACKEND + PREFIX
                + "/contract/" + major
            )

            goal_response = client.get(
                BACKEND + PREFIX
                + "/goals/" + major
            )

            require(
                contract_response.status_code == 200,
                "Contract unavailable"
            )

            require(
                goal_response.status_code == 200,
                "Goal options unavailable"
            )

            contract = contract_response.json()[
                "contract"
            ]

            options = goal_response.json()[
                "goal_options"
            ]

            scores = {
                key: index % 5 + 1
                for index, key in enumerate(
                    contract["required_score_ids"]
                )
            }

            goals = {
                key: values[0]
                for key, values in options.items()
            }

            payload = {
                "major_id": major,
                "scores": scores,
                "duration_weeks": 8,
                "weekly_hours": 5,
                "goal_choices": goals
            }

            validation = client.post(
                PROXY + PREFIX + "/validate",
                json=payload
            )

            check(
                major + " proxy validation",
                validation.status_code == 200
                and validation.json().get(
                    "status"
                ) == "valid"
            )

            direct = client.post(
                BACKEND + PREFIX + "/generate",
                json=payload
            )

            proxied = client.post(
                PROXY + PREFIX + "/generate",
                json=payload
            )

            require(
                direct.status_code == 200,
                f"Backend HTTP {direct.status_code}"
            )

            require(
                proxied.status_code == 200,
                f"Proxy HTTP {proxied.status_code}"
            )

            direct_data = direct.json()
            proxy_data = proxied.json()

            generated += 2

            plan = proxy_data["roadmap"]

            check(
                major + " backend/proxy equality",
                direct_data == proxy_data
            )

            check(
                major + " roadmap structure",
                plan["major_id"] == major
                and len(plan["weeks"]) == 8
                and plan["total_hours"] == 40
                and plan["total_tasks"] == 24
            )

            check(
                major + " no student data saved",
                direct_data.get(
                    "student_data_saved"
                ) is False
                and proxy_data.get(
                    "student_data_saved"
                ) is False
            )

            matrix.append({
                "Major": major,
                "BackendHTTP": direct.status_code,
                "ProxyHTTP": proxied.status_code,
                "Weeks": len(plan["weeks"]),
                "Hours": plan["total_hours"],
                "Tasks": plan["total_tasks"],
                "Fingerprint": plan[
                    "roadmap_fingerprint"
                ]
            })

            if all(
                t["Status"] == "PASS"
                for t in tests[start:]
            ):
                verified_majors.add(major)

        except Exception as error:

            check(
                major + " live generation",
                False,
                repr(error)
            )

    check(
        "All 20 majors verified",
        len(verified_majors) == 20,
        len(verified_majors)
    )

    check(
        "40 live roadmap responses",
        generated == 40,
        generated
    )

    print("\n[5/6] FRONTEND AND INVALID INPUT")

    response = client.get(
        PROXY + "/eaut.html"
    )

    html = ROOT / "07_Frontend/eaut.html"

    check(
        "Frontend HTML matches source",
        response.status_code == 200
        and hashlib.sha256(
            response.content
        ).hexdigest() == sha(html)
    )

    for name, base in [
        ("Backend", BACKEND),
        ("Proxy", PROXY)
    ]:

        response = client.get(
            base + PREFIX + "/contract/UNKNOWN"
        )

        check(
            name + " unknown major rejected",
            response.status_code == 404
        )

        response = client.post(
            base + PREFIX + "/generate",
            json={
                "major_id": "IT",
                "scores": {},
                "duration_weeks": 7,
                "weekly_hours": 0
            }
        )

        check(
            name + " invalid input rejected",
            response.status_code == 422
        )

    print("\n[6/6] PROTECTED FILES")

    for relative, digest in (
        backup_state["Protected"].items()
    ):

        check(
            "Protected " + relative,
            sha(ROOT / relative) == digest
        )

    router = (
        ROOT / "06_Backend"
        / "eaut_unified_roadmap_router_v25.py"
    )

    staged = (
        PREVIOUS
        / "eaut_unified_roadmap_router_v25.py"
    )

    check(
        "Installed router matches tested source",
        sha(router) == sha(staged)
    )

    response = client.get(
        "http://127.0.0.1:8888/lab",
        follow_redirects=False
    )

    check(
        "JupyterLab responds",
        response.status_code in (
            200, 301, 302, 303, 307, 308
        ),
        response.status_code
    )

except Exception as error:

    check(
        "Live verification exception",
        False,
        repr(error)
    )

finally:

    client.close()

    passed = sum(
        t["Status"] == "PASS"
        for t in tests
    )

    failed = sum(
        t["Status"] == "FAIL"
        for t in tests
    )

    report = {
        "Version": "25.02.F.LIVE",
        "Status": (
            "PASS" if failed == 0 else "FAIL"
        ),
        "Pass": passed,
        "Warn": 0,
        "Fail": failed,
        "Total": len(tests),
        "MajorsVerified": len(verified_majors),
        "RoadmapsGenerated": generated,
        "LiveBackendVerified": failed == 0,
        "FrontendProxyVerified": failed == 0,
        "FrontendUIConnected": False,
        "SyntheticDataOnly": True,
        "OutputPath": str(OUTPUT),
        "Tests": tests
    }

    write_json(
        OUTPUT / "LIVE_ROADMAP_MATRIX.json",
        matrix
    )

    write_json(
        OUTPUT / "V25_02_F_LIVE_AUDIT.json",
        report
    )

    print("\n===== V25.02.F.LIVE FINAL REPORT =====")

    for key, value in report.items():

        if key != "Tests":
            print(f"{key}: {value}")

    sys.exit(0 if failed == 0 else 1)