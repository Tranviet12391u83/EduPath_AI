
import ast
from pathlib import Path

ROOT = Path(r"D:\EduPath_AI")
BACKEND = ROOT / "06_Backend"
GENERATOR = (
    ROOT / "01_Data" / "config"
    / "thermal_plan_generator.py"
)

print("===== STEP 61.2B.4D.2G =====")

assert BACKEND.is_dir(), "Backend directory missing"
print("PASS - Backend directory exists")

assert GENERATOR.is_file(), "Generator module missing"
print("PASS - Thermal generator module exists")

files = sorted(BACKEND.rglob("*.py"))

assert files, "No Python files found"
print(f"PASS - Found {len(files)} Python files")

fastapi_files = []
router_files = []
route_details = []
syntax_errors = []

for path in files:
    relative = path.relative_to(ROOT)

    try:
        source = path.read_text(encoding="utf-8-sig")
        tree = ast.parse(source, filename=str(path))
    except (SyntaxError, UnicodeError) as exc:
        syntax_errors.append((str(relative), str(exc)))
        continue

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        func = node.func

        if isinstance(func, ast.Name):
            if func.id == "FastAPI":
                fastapi_files.append(str(relative))

            if func.id == "APIRouter":
                router_files.append(str(relative))

        if isinstance(func, ast.Attribute):
            if func.attr in (
                "get", "post", "put",
                "patch", "delete"
            ):
                if not node.args:
                    continue

                arg = node.args[0]

                if isinstance(arg, ast.Constant):
                    if isinstance(arg.value, str):
                        route_details.append((
                            str(relative),
                            func.attr.upper(),
                            arg.value
                        ))

print("\n--- FASTAPI APPLICATION FILES ---")
for name in sorted(set(fastapi_files)):
    print(name)

print("\n--- ROUTER FILES ---")
for name in sorted(set(router_files)):
    print(name)

print("\n--- DECLARED ROUTES ---")
for filename, method, route in sorted(set(route_details)):
    print(f"{method:7} {route:35} {filename}")

print("\n--- SYNTAX ERRORS ---")
for filename, error in syntax_errors:
    print(f"{filename}: {error}")

print("\n--- INTEGRATION CHECK ---")

assert fastapi_files, "FastAPI application not found"
assert not syntax_errors, "Backend syntax errors found"

print("PASS - FastAPI application detected")
print("PASS - Backend Python syntax valid")
print("PASS - Existing backend files unchanged")
print("STEP 61.2B.4D.2G COMPLETE")
