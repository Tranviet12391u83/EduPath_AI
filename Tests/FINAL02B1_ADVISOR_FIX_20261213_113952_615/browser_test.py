import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

report = Path(sys.argv[1])
checks = []
requests = []
errors = []

def check(name, ok):
    checks.append({
        "Check": name,
        "Status": "PASS" if ok else "FAIL"
    })
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")

try:
    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            service_workers="block"
        )

        page = context.new_page()
        page.set_default_timeout(10000)

        page.on(
            "pageerror",
            lambda error: errors.append(
                type(error).__name__
            )
        )

        # Intercept all network mutations.
        # No real login, registration or database writes.
        def intercept(route):
            request = route.request
            url = request.url

            if request.method == "OPTIONS":
                route.fulfill(
                    status=204,
                    headers={
                        "Access-Control-Allow-Origin":
                            "http://127.0.0.1:5501",
                        "Access-Control-Allow-Methods":
                            "GET, POST, OPTIONS",
                        "Access-Control-Allow-Headers":
                            "content-type, authorization"
                    }
                )
                return

            if url.endswith("/api/k14/auth/login"):
                requests.append("ADVISOR_LOGIN")

                try:
                    body = request.post_data_json
                    valid = (
                        request.method == "POST"
                        and body.get("user_id")
                            == "gv98000099"
                        and body.get("password")
                            == "SyntheticTestOnly2026!"
                    )
                except Exception:
                    valid = False

                check("Login request contract", valid)

                # Deliberately reject synthetic credentials.
                route.fulfill(
                    status=401,
                    headers={
                        "Access-Control-Allow-Origin":
                            "http://127.0.0.1:5501"
                    },
                    content_type="application/json",
                    body=json.dumps({
                        "detail": "Unauthorized"
                    })
                )
                return

            if request.method not in ("GET", "HEAD"):
                requests.append("BLOCKED_MUTATION")
                route.abort()
                return

            if not url.startswith((
                "http://127.0.0.1:5501/",
                "http://127.0.0.1:8000/"
            )):
                route.abort()
                return

            route.continue_()

        page.route("**/*", intercept)

        response = page.goto(
            "http://127.0.0.1:5501/eaut.html"
            "?audit=FINAL02B1#profile",
            wait_until="domcontentloaded"
        )

        check(
            "Production HTTP 200",
            response is not None
            and response.status == 200
        )

        page.wait_for_function(
            "() => !!window.EduPathSimplePortalV1"
        )

        check("Modern portal initialized", True)

        chooser = page.locator("#epRoleChooser1P2")

        advisor = chooser.locator(
            '[data-role="advisor"]'
        ).first

        advisor.click()

        password = page.locator(
            "#epSimpleAdvisorPassword"
        )

        check(
            "Advisor password field visible",
            password.is_visible()
        )

        page.locator("#epRoleId1P2").fill(
            "gv98000099"
        )

        password.fill("SyntheticTestOnly2026!")

        submit = page.locator(
            '#epRoleForm1P2 button[type="submit"]'
        ).first

        check(
            "Advisor submit enabled",
            submit.is_enabled()
        )

        submit.click()

        page.wait_for_function(
            """() => {
                const status = document.getElementById(
                    'epRoleStatus1P2'
                );
                return status &&
                    status.textContent.includes(
                        'Unauthorized'
                    );
            }""",
            timeout=10000
        )

        check(
            "Modern login handler reached",
            requests.count("ADVISOR_LOGIN") == 1
        )

        check(
            "Invalid credentials rejected",
            not page.evaluate(
                """() => document.documentElement
                    .classList.contains(
                        'ep-simple-advisor-active'
                    )"""
            )
        )

        check(
            "Password cleared after rejection",
            password.input_value() == ""
        )

        check(
            "Submit unlocked after rejection",
            submit.is_enabled()
        )

        check(
            "No student session created",
            page.evaluate(
                """() => sessionStorage.getItem(
                    'edupath_active_student_v1'
                ) === null"""
            )
        )

        # Verify student role still exposes 20 majors.
        chooser.locator(
            '[data-role="student"]'
        ).first.click()

        check(
            "Student role remains available",
            page.locator(
                "#epStudentFields1P2"
            ).is_visible()
        )

        majors = page.locator(
            "#epRoleMajor1P2 option"
        ).evaluate_all(
            """options => options.filter(
                o => o.value && !o.disabled
            ).map(o => o.value)"""
        )

        check(
            "Student catalog retains 20 majors",
            len(set(majors)) == 20
        )

        check(
            "No unexpected mutation attempted",
            "BLOCKED_MUTATION" not in requests
        )

        context.close()
        browser.close()

except Exception as error:
    check(
        "Browser runtime: " + type(error).__name__,
        False
    )

passed = sum(
    item["Status"] == "PASS"
    for item in checks
)

failed = len(checks) - passed

result = {
    "Stage": "FINAL02B1_BROWSER",
    "Status": "PASS" if failed == 0 else "FAIL",
    "Passed": passed,
    "Failed": failed,
    "Total": len(checks),
    "RealAuthenticationTested": False,
    "MockRejectionTested": True,
    "ProductionMutationAllowed": False,
    "PageErrorCount": len(errors),
    "Checks": checks
}

(report / "BROWSER_REPORT.json").write_text(
    json.dumps(result, indent=2),
    encoding="utf-8"
)

print("=" * 65)
print(f"BROWSER: {passed}/{len(checks)}")
print(f"FAIL: {failed}")
print(f"Page errors: {len(errors)}")
print("=" * 65)

sys.exit(0 if failed == 0 else 1)