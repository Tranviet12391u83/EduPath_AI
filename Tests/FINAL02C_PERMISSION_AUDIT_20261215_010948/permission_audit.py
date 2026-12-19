import getpass
import json
import os
import sqlite3
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8000"
DB = Path(r"D:\EduPath_AI\08_Database\edupath_k14.sqlite3")

def call(method, path, payload=None, token=None):
    headers = {"Accept": "application/json"}
    data = None

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    if token:
        headers["Authorization"] = "Bearer " + token

    request = Request(BASE + path, data=data, headers=headers, method=method)

    try:
        with urlopen(request, timeout=15) as response:
            raw = response.read()
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                body = {}
            return response.status, body
    except HTTPError as error:
        raw = error.read()
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            body = {}
        return error.code, body
    except URLError:
        return None, {}

def check(name, passed):
    print(("PASS: " if passed else "FAIL: ") + name)

def student_samples(advisor_id):
    uri = DB.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as db:
        assigned = db.execute("""
            SELECT s.student_id
            FROM students AS s
            JOIN accounts AS a
              ON a.user_id = s.student_id
             AND a.role = 'student'
             AND a.is_active = 1
            JOIN advisor_student_assignments AS x
              ON x.student_id = s.student_id
             AND x.advisor_id = ?
             AND x.is_active = 1
            ORDER BY s.student_id
            LIMIT 1
        """, (advisor_id,)).fetchone()

        unassigned = db.execute("""
            SELECT s.student_id
            FROM students AS s
            JOIN accounts AS a
              ON a.user_id = s.student_id
             AND a.role = 'student'
             AND a.is_active = 1
            WHERE NOT EXISTS (
                SELECT 1
                FROM advisor_student_assignments AS x
                WHERE x.student_id = s.student_id
                  AND x.advisor_id = ?
                  AND x.is_active = 1
            )
            ORDER BY s.student_id
            LIMIT 1
        """, (advisor_id,)).fetchone()

    return (
        assigned[0] if assigned else None,
        unassigned[0] if unassigned else None,
    )

advisor_id = input("Advisor ID [gv15082006]: ").strip() or "gv15082006"
password = os.environ.pop("EDUPATH_AUDIT_PASSWORD", None)
if not password:
    password = getpass.getpass("Advisor password (hidden): ")

token = None
logged_out = False

try:
    status, login = call(
        "POST",
        "/api/k14/auth/login",
        {"user_id": advisor_id, "password": password},
    )
    password = None

    if status != 200 or login.get("role") != "advisor" or not login.get("access_token"):
        print(f"Login diagnostic: HTTP={status}, role={login.get('role')}, has_token={bool(login.get('access_token'))}, detail={login.get('detail')}")
        check("Advisor login and role", False)
        sys.exit(1)

    token = login["access_token"]
    check("Advisor login and role", True)

    status, assigned_response = call(
        "GET", "/api/k14/data/advisors/me/students", token=token
    )
    check(
        "Assigned-students endpoint returns only current advisor",
        status == 200 and assigned_response.get("advisor_id") == advisor_id
    )

    status, simple_response = call(
        "GET", "/api/simple/advisors/students", token=token
    )
    check(
        "Simple advisor dashboard endpoint requires advisor session",
        status == 200 and simple_response.get("advisor_id") == advisor_id
    )

    assigned_id, unassigned_id = student_samples(advisor_id)

    if assigned_id:
        status, _ = call(
            "GET", f"/api/k14/data/students/{assigned_id}", token=token
        )
        check("Assigned student profile is accessible", status == 200)

        status, _ = call(
            "GET",
            f"/api/k14/data/advisors/me/students/{assigned_id}/history",
            token=token,
        )
        check("Assigned student history is accessible", status == 200)
    else:
        print("WARN: Không có sinh viên được phân công để kiểm tra quyền cho phép.")

    if unassigned_id:
        status, _ = call(
            "GET", f"/api/k14/data/students/{unassigned_id}", token=token
        )
        check("Unassigned student profile is denied", status == 404)

        status, _ = call(
            "GET",
            f"/api/k14/data/advisors/me/students/{unassigned_id}/history",
            token=token,
        )
        check("Unassigned student history is denied", status == 404)
    else:
        print("WARN: Không có sinh viên ngoài assignment để kiểm tra quyền từ chối.")

    status, _ = call("GET", "/api/k14/data/students/me", token=token)
    check("Advisor cannot use student-only endpoint", status == 403)

    status, _ = call("POST", "/api/k14/auth/logout", {}, token=token)
    logged_out = status == 200
    check("Advisor logout revokes test session", logged_out)

    status, _ = call("GET", "/api/k14/auth/me", token=token)
    check("Revoked session is rejected", status == 401)

finally:
    if token and not logged_out:
        call("POST", "/api/k14/auth/logout", {}, token=token)

