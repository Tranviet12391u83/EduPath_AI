import ast
import json
import re
import sqlite3
import sys
import urllib.request
from pathlib import Path

root = Path(sys.argv[1])
output = Path(sys.argv[2])
db = Path(sys.argv[3])

parts = []
checks = []


def check(name, ok):
    checks.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")


def section(name, value):
    parts.append(
        "\n" + "=" * 70 + "\n"
        + name + "\n"
        + "=" * 70 + "\n"
        + str(value) + "\n"
    )


def redact(source):
    # Redact likely hardcoded credential literals.
    # Keep variable names and authentication logic.
    pattern = (
        r'(?im)(\b(?:[\w]*(?:password|passwd|secret|'
        r'api_key|access_token|refresh_token|'
        r'password_hash|token_hash)[\w]*)'
        r'["\']?\s*[:=]\s*)'
        r'(["\'])(.*?)\2'
    )

    source = re.sub(
        pattern,
        lambda m: (
            m.group(1)
            + m.group(2)
            + "[REDACTED]"
            + m.group(2)
        ),
        source
    )

    source = re.sub(
        r'(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]{16,}',
        r'\1[REDACTED]',
        source
    )

    source = re.sub(
        r'\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}',
        '[REDACTED_HASH]',
        source
    )

    source = re.sub(
        r'eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+'
        r'\.[A-Za-z0-9_-]+',
        '[REDACTED_JWT]',
        source
    )

    return source


# 1. Live API contracts.

with urllib.request.urlopen(
    "http://127.0.0.1:8000/openapi.json",
    timeout=10
) as response:
    spec = json.load(response)

selected = {}

for path, methods in spec.get("paths", {}).items():
    if re.search(r'advisor|/auth/', path, re.I):
        selected[path] = methods

schemas = spec.get("components", {}).get(
    "schemas", {}
)

needed = set()


def collect_refs(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "$ref" and isinstance(item, str):
                if item.startswith(
                    "#/components/schemas/"
                ):
                    name = item.rsplit("/", 1)[-1]

                    if name not in needed:
                        needed.add(name)
                        collect_refs(
                            schemas.get(name, {})
                        )
            else:
                collect_refs(item)

    elif isinstance(value, list):
        for item in value:
            collect_refs(item)


collect_refs(selected)

contract = {
    "paths": selected,
    "schemas": {
        name: schemas[name]
        for name in sorted(needed)
        if name in schemas
    },
    "securitySchemes": spec.get(
        "components", {}
    ).get("securitySchemes", {})
}

# Remove example/default values that could contain
# actual credentials.

def clean_examples(value):
    if isinstance(value, dict):
        return {
            k: clean_examples(v)
            for k, v in value.items()
            if k not in (
                "example", "examples", "default"
            )
        }

    if isinstance(value, list):
        return [clean_examples(v) for v in value]

    return value


section(
    "LIVE ADVISOR AUTH API CONTRACT",
    redact(json.dumps(
        clean_examples(contract),
        indent=2,
        ensure_ascii=False
    ))
)

check(
    "K14 login API available",
    "/api/k14/auth/login" in selected
)

check(
    "K14 session API available",
    "/api/k14/auth/me" in selected
)

check(
    "K14 logout API available",
    "/api/k14/auth/logout" in selected
)

check(
    "Advisor assigned students API available",
    "/api/k14/data/advisors/me/students"
    in selected
)

# 2. Backend authentication and authorization source.

backend = root / "06_Backend"

backend_files = []

for file in sorted(backend.glob("*.py")):

    source = file.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    if not (
        file.name in (
            "eaut_k14_auth_core.py",
            "eaut_k14_database.py"
        )
        or re.search(
            r'auth/login|auth/me|auth/logout|'
            r'advisors/me/students|'
            r'authenticate_advisor|'
            r'def assigned_students|'
            r'def advisor_student_history',
            source
        )
    ):
        continue

    backend_files.append(file.name)

    try:
        tree = ast.parse(source)
        lines = source.splitlines()

        extracted = []

        for node in tree.body:

            if isinstance(
                node,
                (ast.Import, ast.ImportFrom)
            ):
                extracted.append(
                    ast.get_source_segment(
                        source, node
                    ) or ""
                )

            elif isinstance(
                node,
                (ast.FunctionDef,
                 ast.AsyncFunctionDef,
                 ast.ClassDef)
            ):

                start = min(
                    [node.lineno]
                    + [
                        d.lineno
                        for d in getattr(
                            node,
                            "decorator_list",
                            []
                        )
                    ]
                )

                block = "\n".join(
                    lines[
                        start - 1:node.end_lineno
                    ]
                )

                # Exclude provisioning/seed routines
                # that may embed account credentials.

                if re.search(
                    r'seed|bootstrap|provision|'
                    r'create_demo|init_demo|'
                    r'create_account|reset_password',
                    node.name,
                    re.I
                ):
                    continue

                extracted.append(
                    f"\n# SOURCE LINE {start}\n"
                    + redact(block)
                )

        section(
            str(file.relative_to(root)),
            "\n".join(extracted)
        )

    except SyntaxError as error:

        section(
            str(file.relative_to(root)),
            f"AST parse error: {error}"
        )

    print("[INFO] Backend:", file.name)

check(
    "Authentication source discovered",
    len(backend_files) > 0
)

# 3. Frontend active modules.

frontend = root / "07_Frontend"
entry = frontend / "eaut.html"

html = entry.read_text(
    encoding="utf-8-sig",
    errors="replace"
)

refs = re.findall(
    r'<script\b[^>]*\bsrc\s*=\s*'
    r'["\']([^"\']+)["\']',
    html,
    re.I
)

section(
    "ACTIVE SCRIPT ORDER",
    "\n".join(
        f"{i + 1:03d}: {ref}"
        for i, ref in enumerate(refs)
    )
)

required = {
    "eaut_simple_portal_v1.js",
    "eaut_account_ui_1p3e.js"
}

frontend_files = []

for ref in refs:

    relative = re.split(
        r'[?#]', ref
    )[0].lstrip("/")

    file = frontend / relative

    if not file.is_file():
        continue

    source = file.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    if (
        file.name in required
        or re.search(
            r'/api/k14/auth/|'
            r'/api/k14/data/advisors/|'
            r'advisorLogin|advisor_login|'
            r'EduPathAuth|'
            r'/api/simple/advisors/students',
            source
        )
    ):

        frontend_files.append(file.name)

        section(
            str(file.relative_to(root)),
            redact(source)
        )

        print("[INFO] Frontend:", file.name)

check(
    "Active advisor portal source available",
    "eaut_simple_portal_v1.js"
    in frontend_files
)

# 4. Database schema only.
# No SELECT of account records.

conn = sqlite3.connect(
    db.resolve().as_uri() + "?mode=ro",
    uri=True
)

try:

    conn.execute("PRAGMA query_only = ON")

    names = (
        "accounts",
        "advisors",
        "students",
        "auth_sessions",
        "auth_login_limits",
        "advisor_student_assignments",
        "consultation_history",
        "simple_student_registry",
        "simple_student_progress"
    )

    matrix = {}

    for name in names:

        columns = conn.execute(
            f'PRAGMA table_info("{name}")'
        ).fetchall()

        foreign_keys = conn.execute(
            f'PRAGMA foreign_key_list("{name}")'
        ).fetchall()

        matrix[name] = {
            "columns": [
                {
                    "name": col[1],
                    "type": col[2],
                    "not_null": bool(col[3]),
                    "primary_key": bool(col[5])
                }
                for col in columns
            ],
            "foreign_keys": foreign_keys
        }

    section(
        "AUTH DATABASE SCHEMA ONLY",
        json.dumps(
            matrix,
            indent=2,
            ensure_ascii=False
        )
    )

    check(
        "Account schema available",
        bool(matrix["accounts"]["columns"])
    )

    check(
        "Advisor assignment schema available",
        bool(
            matrix[
                "advisor_student_assignments"
            ]["columns"]
        )
    )

finally:
    conn.close()

# 5. Export evidence.

section(
    "SOURCE INVENTORY",
    json.dumps({
        "BackendFiles": backend_files,
        "FrontendFiles": frontend_files,
        "APICandidates": len(selected),
        "AccountRecordsExported": False,
        "SessionRecordsExported": False
    }, indent=2)
)

output.write_text(
    "\n".join(parts),
    encoding="utf-8"
)

check("Source report created", output.is_file())

passed = sum(checks)
failed = len(checks) - passed

print("=" * 65)
print(f"FINAL02A: {passed}/{len(checks)}")
print(f"Failed: {failed}")
print(f"Report size: {output.stat().st_size} bytes")
print("=" * 65)

sys.exit(0 if failed == 0 else 1)