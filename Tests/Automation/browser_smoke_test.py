from playwright.sync_api import sync_playwright

with sync_playwright() as p:

    browser = p.chromium.launch(headless=True)

    try:
        context = browser.new_context()
        page = context.new_page()

        page.set_content(
            "<html><head>"
            "<title>EduPath Automation</title>"
            "</head><body>"
            "<button id='test'>Test</button>"
            "</body></html>"
        )

        assert page.title() == "EduPath Automation"
        assert page.locator("#test").count() == 1

        result = page.evaluate("() => 10 + 20")
        assert result == 30

        print("Browser launch: PASS")
        print("DOM access: PASS")
        print("JavaScript execution: PASS")
        print("Browser version:", browser.version)

        context.close()

    finally:
        browser.close()

print("BROWSER SMOKE TEST PASS")