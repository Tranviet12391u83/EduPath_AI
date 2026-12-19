
import sys
from pathlib import Path
from importlib import import_module

from fastapi.testclient import TestClient

ROOT = Path(r"D:\EduPath_AI")

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

print("===== STEP 61.2B.4D.2H.4C =====")

# Import ung dung FastAPI chinh
main_module = import_module("06_Backend.main")
app = main_module.app

client = TestClient(app)

# Kiem tra danh sach API
routes = {
    (method, route.path)
    for route in app.routes
    for method in getattr(route, "methods", [])
}

required_routes = [
    ("GET", "/"),
    ("GET", "/health"),
    ("GET", "/careers"),
    ("POST", "/analyze"),
    ("POST", "/academic/analyze"),
    ("POST", "/eaut/thermal/roadmap")
]

for method, path in required_routes:
    assert (method, path) in routes, (
        f"Missing route: {method} {path}"
    )

print("PASS - Existing and new routes registered")

# Kiem tra API health
response = client.get("/health")

assert response.status_code == 200, (
    response.status_code,
    response.text
)

print("PASS - Existing health endpoint")

# Kiem tra API careers
response = client.get("/careers")

assert response.status_code == 200, (
    response.status_code,
    response.text
)

print("PASS - Existing careers endpoint")

# Du lieu sinh vien nganh Nhiet - Dien lanh
scores = {
    f"T{i:02d}": 3
    for i in range(1, 10)
}

payload = {
    "scores": scores,
    "t10": "Thiết kế hệ thống HVAC",
    "t11": "Học thiết kế và tính toán",
    "t12": "Thiết kế HVAC",
    "weekly_hours": 10.0,
    "duration": 8
}

endpoint = "/eaut/thermal/roadmap"

# Kiem tra API moi
for duration in (4, 8, 12):
    data = {**payload, "duration": duration}

    response = client.post(endpoint, json=data)

    assert response.status_code == 200, (
        response.status_code,
        response.text
    )

    plan = response.json()

    assert plan["major_id"] == "THERMAL"
    assert len(plan["weeks"]) == duration

    for week in plan["weeks"]:
        assert sum(
            a["hours"]
            for a in week["activities"]
        ) == 10.0

        assert all(
            a["hours"] >= 0.5
            for a in week["activities"]
        )

    print(f"PASS - Thermal roadmap {duration} weeks")

# Kiem tra du lieu khong hop le
invalid = {
    **payload,
    "weekly_hours": 0
}

response = client.post(endpoint, json=invalid)

assert response.status_code == 422, (
    response.status_code,
    response.text
)

print("PASS - Invalid input rejected")

print("\nPASS - Main FastAPI integration")
print("PASS - Existing routes retained")
print("PASS - Thermal API operational")
print("STEP 61.2B.4D.2H.4C COMPLETE")
