import json
import sys
import re
import getpass
import urllib.request
import urllib.error

from pathlib import Path
from playwright.sync_api import sync_playwright

report = Path(sys.argv[1])
base = "http://127.0.0.1:8000"
web = "http://127.0.0.1:5501"

checks = []
errors = []
tokens = []
responses = {}
blocked = []

def check(name, ok, required=True):
    status = "PASS" if ok else "FAIL"
    checks.append({"Check": name, "Status": status})
    print(f"[{status}] {name}", flush=True)

    if not ok and required:
        raise RuntimeError(name)

def api(path, token=None, method="GET"):
    headers = {}

    if token:
        headers["Authorization"] = "Bearer " + token

    data = None

    if method == "POST":
        headers["Content-Type"] = "application/json"
        data = b"{}"

    request = urllib.request.Request(
        base + path,
        headers=headers,
        data=data,
        method=method
    )

    try:
        with urllib.request.urlopen(
            request, timeout=10
        ) as response:
            return response.status, json.load(response)

    except urllib.error.HTTPError as error:
        return error.code, {}

def observe(response):
    url = response.url

    if not url.startswith(base + "/api/"):
        return

    path = url[len(base):].split("?")[0]
    responses[path] = response.status

    if (
        path == "/api/k14/auth/login"
        and response.status == 200
    ):
        try:
            data = response.json()
            token = data.get("access_token")

            if isinstance(token, str) and token:
                tokens.append(token)
        except Exception:
            pass

try:
    advisor_id = input("Advisor ID: ").strip().lower()

    check(
        "Advisor ID format",
        bool(re.fullmatch(r"gv\d{8}", advisor_id))
    )

    password = getpass.getpass("Advisor password: ")

    check("Password supplied", bool(password))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            service_workers="block"
        )

        page = context.new_page()
        page.set_default_timeout(15000)

        page.on("response", observe)

        page.on(
            "pageerror",
            lambda error: errors.append(
                type(error).__name__
            )
        )

        def intercept(route):
            request = route.request
            url = request.url
            method = request.method

            if not url.startswith((
                web + "/",
                base + "/"
            )):
                route.abort()
                return

            allowed = (
                base + "/api/k14/auth/login",
                base + "/api/k14/auth/logout"
            )

            if method not in ("GET", "HEAD", "OPTIONS"):
                if url not in allowed or method != "POST":
                    blocked.append("UNEXPECTED_MUTATION")
                    route.abort()
                    return

            route.continue_()

        page.route("**/*", intercept)

        try:
            response = page.goto(
                web + "/eaut.html?audit=FINAL02B2#profile",
                wait_until="domcontentloaded"
            )

            check(
                "Production website HTTP 200",
                response.status == 200
            )

            page.wait_for_function(
                "() => !!window.EduPathSimplePortalV1"
            )

            check("Modern portal ready", True)

            chooser = page.locator("#epRoleChooser1P2")

            chooser.locator(
                '[data-role="advisor"]'
            ).first.click()

            page.locator("#epRoleId1P2").fill(advisor_id)

            page.locator(
                "#epSimpleAdvisorPassword"
            ).fill(password)

            del password

            submit = page.locator(
                '#epRoleForm1P2 button[type="submit"]'
            ).first

            print("\n[1] REAL LOGIN", flush=True)

            with page.expect_response(
                lambda r: (
                    r.url == base + "/api/k14/auth/login"
                    and r.request.method == "POST"
                )
            ) as login_response:

                submit.click()

            login = login_response.value

            print("\n===== HTTP DIAGNOSTIC =====", flush=True)
            print("HTTP status:", login.status, flush=True)

            diagnosis = {
                200: "AUTHENTICATION_SUCCESS",
                400: "INVALID_REQUEST",
                401: "AUTHENTICATION_REJECTED",
                403: "ACCESS_DENIED",
                404: "ENDPOINT_NOT_FOUND",
                422: "REQUEST_VALIDATION_ERROR",
                429: "LOGIN_RATE_LIMITED",
                500: "BACKEND_INTERNAL_ERROR",
                502: "BACKEND_GATEWAY_ERROR",
                503: "BACKEND_UNAVAILABLE"
            }.get(login.status, "UNEXPECTED_HTTP_STATUS")

            print("Diagnosis:", diagnosis, flush=True)

            retry_after = login.headers.get("retry-after")

            if retry_after and retry_after.isdigit():
                print("Retry-After:", retry_after, flush=True)

            if login.status == 422:
                try:
                    payload = login.json()
                    detail = payload.get("detail", [])

                    if isinstance(detail, list):
                        for item in detail:
                            if isinstance(item, dict):
                                print(
                                    "Validation location:",
                                    item.get("loc", []),
                                    "Type:",
                                    item.get("type", ""),
                                    flush=True
                                )
                except Exception:
                    pass

            diagnostic = {
                "HTTPStatus": login.status,
                "Diagnosis": diagnosis,
                "RetryAfter": (
                    retry_after
                    if retry_after and retry_after.isdigit()
                    else None
                ),
                "CredentialsExported": False,
                "TokenExported": False
            }

            (report / "HTTP_DIAGNOSTIC.json").write_text(
                json.dumps(diagnostic, indent=2),
                encoding="utf-8"
            )

            print("===== END HTTP DIAGNOSTIC =====\n", flush=True)

            check("Real login HTTP 200", login.status == 200)

            login_data = login.json()
            token = login_data.get("access_token")

            if token and token not in tokens:
                tokens.append(token)

            check("Server role is advisor",
                  login_data.get("role") == "advisor")

            check("Server issued session token", bool(token))

            page.wait_for_function(
                """() => document.documentElement
                    .classList.contains(
                        'ep-simple-advisor-active'
                    )"""
            )

            check("Advisor mode activated", True)

            status, identity = api(
                "/api/k14/auth/me", token
            )

            check("Authenticated session HTTP 200",
                  status == 200)

            check(
                "Session identity matches",
                identity.get("user_id") == advisor_id
                and identity.get("role") == "advisor"
            )

            print("\n[2] DASHBOARD", flush=True)

            page.locator(
                "#epSimpleAdvisorNotice"
            ).wait_for(state="visible")

            page.wait_for_function(
                """() => document.getElementById(
                    'epSimpleAdvisorNotice'
                )?.textContent.includes(
                    'Đã đồng bộ với máy chủ'
                )"""
            )

            check("Advisor dashboard synchronized", True)

            check(
                "Shared students API HTTP 200",
                responses.get(
                    "/api/simple/advisors/students"
                ) == 200
            )

            check(
                "Login chooser hidden",
                not chooser.is_visible()
            )

            logout = page.get_by_role(
                "button",
                name="Đăng xuất cố vấn",
                exact=True
            )

            check(
                "Advisor logout button visible",
                logout.is_visible()
            )

            check(
                "Unique account header",
                page.locator(
                    '[id="epAccountHeader1P3E"]'
                ).count() == 1
            )

            check(
                "Password field cleared",
                page.locator(
                    "#epSimpleAdvisorPassword"
                ).input_value() == ""
            )

            check(
                "No active student session",
                page.evaluate(
                    """() => sessionStorage.getItem(
                        'edupath_active_student_v1'
                    ) === null"""
                )
            )

            check(
                "Token absent from browser storage",
                page.evaluate(
                    """token => {
                        for (const storage of [
                            localStorage, sessionStorage
                        ]) {
                            for (
                                let i = 0;
                                i < storage.length;
                                i++
                            ) {
                                const key = storage.key(i);
                                if (
                                    key.includes(token) ||
                                    (storage.getItem(key) || '')
                                        .includes(token)
                                ) return false;
                            }
                        }
                        return true;
                    }""",
                    token
                )
            )

            print("\n[3] PROTECTED API", flush=True)

            status, data = api(
                "/api/simple/advisors/students", token
            )

            check(
                "Shared students response valid",
                status == 200
                and isinstance(data.get("students"), list)
            )

            print(
                "Shared students count:",
                len(data["students"])
            )

            status, assigned = api(
                "/api/k14/data/advisors/me/students",
                token
            )

            check(
                "Assigned students response valid",
                status == 200
                and assigned.get("advisor_id") == advisor_id
                and isinstance(
                    assigned.get("students"), list
                )
            )

            print(
                "Assigned students count:",
                len(assigned["students"])
            )

            if assigned["students"]:
                student_id = str(
                    assigned["students"][0]["student_id"]
                )

                path = (
                    "/api/k14/data/advisors/me/students/"
                    + urllib.parse.quote(student_id, safe="")
                    + "/history"
                )

                status, history = api(path, token)

                check(
                    "Assigned student history API",
                    status == 200
                    and history.get("student_id") == student_id
                    and history.get("advisor_id") == advisor_id
                    and isinstance(history.get("notes"), list)
                )
            else:
                print(
                    "[WARN] No assigned student available "
                    "for history test"
                )

            print("\n[4] LOGOUT", flush=True)

            with page.expect_response(
                lambda r: (
                    r.url == base + "/api/k14/auth/logout"
                    and r.request.method == "POST"
                )
            ) as logout_response:

                logout.click()

            check(
                "Server logout HTTP 200",
                logout_response.value.status == 200
            )

            page.wait_for_function(
                """() => !document.documentElement
                    .classList.contains(
                        'ep-simple-advisor-active'
                    )"""
            )

            check("Advisor mode cleared", True)

            check(
                "Advisor dashboard removed",
                page.locator(
                    "#epSimpleAdvisorNotice"
                ).count() == 0
            )

            check(
                "Login chooser restored",
                chooser.is_visible()
            )

            status, _ = api("/api/k14/auth/me", token)

            check("Old session rejected", status == 401)

            for path in (
                "/api/simple/advisors/students",
                "/api/k14/data/advisors/me/students"
            ):
                status, _ = api(path)

                check(
                    "Unauthenticated request denied: " + path,
                    status in (401, 403)
                )

                status, _ = api(path, token)

                check(
                    "Revoked session denied: " + path,
                    status in (401, 403)
                )

            check(
                "No unexpected write requests",
                not blocked
            )

            check("No JavaScript runtime errors", not errors)

        finally:
            # Revoke any session created by this test,
            # including sessions from interrupted tests.
            for token in tokens:
                try:
                    status, _ = api(
                        "/api/k14/auth/me", token
                    )

                    if status == 200:
                        api(
                            "/api/k14/auth/logout",
                            token,
                            method="POST"
                        )

                    status, _ = api(
                        "/api/k14/auth/me", token
                    )

                    check(
                        "Test session cleanup",
                        status == 401,
                        required=False
                    )

                except Exception:
                    check(
                        "Test session cleanup",
                        False,
                        required=False
                    )

            context.close()
            browser.close()

except Exception as error:
    check(
        "Runtime completion: " + type(error).__name__,
        False,
        required=False
    )

passed = sum(
    item["Status"] == "PASS"
    for item in checks
)

failed = len(checks) - passed

result = {
    "Stage": "FINAL02B2",
    "Status": "PASS" if failed == 0 else "FAIL",
    "Passed": passed,
    "Failed": failed,
    "Total": len(checks),
    "RealAuthentication": True,
    "CredentialsExported": False,
    "TokensExported": False,
    "StudentRecordsExported": False,
    "PageErrorCount": len(errors),
    "Checks": checks
}

(report / "REPORT.json").write_text(
    json.dumps(result, indent=2),
    encoding="utf-8"
)

print("\n" + "=" * 65)
print("FINAL02B2", result["Status"])
print(f"PASS: {passed}/{len(checks)}")
print(f"FAIL: {failed}")
print("=" * 65)

sys.exit(0 if failed == 0 else 1)