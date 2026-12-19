
import sys
from pathlib import Path
from importlib import import_module

from fastapi.testclient import TestClient

ROOT = Path(r"D:\EduPath_AI")
sys.path.insert(0, str(ROOT))

main = import_module("06_Backend.main")
app = main.app

client = TestClient(app)

print("===== STEP 61.2B.4D.2H.4D =====")

# 1. Kiem tra cac route cu va moi
required_routes = {
    ("GET", "/"),
    ("GET", "/health"),
    ("GET", "/careers"),
    ("POST", "/analyze"),
    ("POST", "/academic/analyze"),
    ("POST", "/eaut/thermal/roadmap")
}

# Dung OpenAPI de lay cac endpoint thuc te
schema = app.openapi()
paths = schema["paths"]

actual_routes = set()

for path, methods in paths.items():
    for method in methods:
        if method.lower() in {
            "get", "post", "put",
            "patch", "delete"
        }:
            actual_routes.add(
                (method.upper(), path)
            )

missing = required_routes - actual_routes

if missing:
    for method, path in sorted(missing):
        print("FAIL - Missing:", method, path)
    raise AssertionError("Required routes missing")

print("PASS - All required routes registered")

# 2. Kiem tra API goc
response = client.get("/")
assert response.status_code == 200, response.text
print("PASS - Root endpoint")

# 3. Kiem tra health
response = client.get("/health")
assert response.status_code == 200, response.text
print("PASS - Health endpoint")

# 4. Kiem tra careers
response = client.get("/careers")
assert response.status_code == 200, response.text
print("PASS - Careers endpoint")

# 5. Kiem tra OpenAPI
response = client.get("/openapi.json")
assert response.status_code == 200, response.text

openapi = response.json()

assert "/academic/analyze" in openapi["paths"]
assert "/eaut/thermal/roadmap" in openapi["paths"]

print("PASS - OpenAPI schema")

# 6. Kiem tra khong trung route
duplicates = []

seen = set()

for route in app.routes:
    path = getattr(route, "path", None)
    methods = getattr(route, "methods", None)

    if path is None or methods is None:
        continue

    for method in methods:
        key = (method, path)

        if key in seen:
            duplicates.append(key)

        seen.add(key)

assert not duplicates, (
    f"Duplicate routes: {duplicates}"
)

print("PASS - No duplicate HTTP routes")

print("\nPASS - Backend regression smoke test")
print("PASS - Existing endpoints reachable")
print("PASS - Academic and Thermal routes declared")
print("STEP 61.2B.4D.2H.4D COMPLETE")
