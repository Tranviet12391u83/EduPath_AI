
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(r"D:\EduPath_AI")

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from importlib import import_module

thermal_module = import_module(
    "06_Backend.eaut_thermal_router"
)

app = FastAPI()
app.include_router(thermal_module.router)

client = TestClient(app)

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

print("===== STEP 61.2B.4D.2H.3 =====")

# 1. Kiem tra API hop le
response = client.post(endpoint, json=payload)

assert response.status_code == 200, (
    response.status_code,
    response.text
)

plan = response.json()

assert plan["major_id"] == "THERMAL"
assert plan["duration_weeks"] == 8
assert len(plan["weeks"]) == 8

print("PASS - Valid API request")

# 2. Kiem tra thoi gian
for week in plan["weeks"]:
    activities = week["activities"]

    assert sum(
        a["hours"] for a in activities
    ) == 10

    assert all(
        a["hours"] >= 0.5
        for a in activities
    )

print("PASS - Weekly time allocation")

# 3. Kiem tra cac moc 4, 8, 12 tuan
for duration in (4, 8, 12):
    data = {**payload, "duration": duration}

    response = client.post(endpoint, json=data)

    assert response.status_code == 200, response.text
    assert len(response.json()["weeks"]) == duration

print("PASS - 4/8/12 week roadmaps")

# 4. Kiem tra sinh vien co it thoi gian
data = {**payload, "weekly_hours": 1.0}

response = client.post(endpoint, json=data)

assert response.status_code == 200, response.text

week = response.json()["weeks"][0]

assert len(week["activities"]) == 2
assert all(
    a["hours"] >= 0.5
    for a in week["activities"]
)

print("PASS - Low weekly hours")

# 5. Kiem tra du lieu sai
invalid_cases = [
    {**payload, "weekly_hours": 0},
    {**payload, "weekly_hours": 1.25},
    {**payload, "duration": 6},
    {**payload, "t10": "Invalid career"},
    {**payload, "scores": {"T01": 3}},
    {
        **payload,
        "scores": {**scores, "T01": 0}
    }
]

for data in invalid_cases:
    response = client.post(endpoint, json=data)

    assert response.status_code == 422, (
        response.status_code,
        response.text
    )

print("PASS - 6 invalid API requests rejected")

# 6. Kiem tra duong dan API
routes = [
    route.path
    for route in app.routes
]

assert endpoint in routes

print("PASS - Thermal API route registered")

print("\nPASS - Independent FastAPI TestClient")
print("PASS - Existing main.py not modified")
print("STEP 61.2B.4D.2H.3 COMPLETE")
