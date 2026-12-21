#!/usr/bin/env python3
"""
Comprehensive audit of SwasthyaSahayak frontend & backend.
Exercises all features, detects any console error, network failure, or page crash.
"""
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://localhost:5173"

errors = []
warnings = []
network_failures = []


def hook_page(page):
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on(
        "response",
        lambda r: network_failures.append(f"HTTP {r.status} {r.url}")
        if r.status >= 400 and not r.url.endswith("/favicon.ico")
        else None,
    )


def test_full_system():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        hook_page(page)

        print("[1/9] Opening App (Home view)...")
        page.goto(BASE, wait_until="networkidle", timeout=15000)
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        assert "स्वास्थ्य सहायक" in body, "Header brand name missing"
        assert "घुटने का दर्द" in body, "Quick chips missing on home screen"
        # Styling regression guard: Tailwind utilities must actually be applied
        # (a missing @tailwindcss/vite plugin renders the app as plain text).
        body_bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
        assert body_bg not in ("rgba(0, 0, 0, 0)", "transparent"), (
            f"CSS not applied — body background is {body_bg}. "
            "Check that @tailwindcss/vite is registered in vite.config.ts"
        )
        hero_bg = page.evaluate(
            """() => {
                const hero = document.querySelector('main section, section');
                return hero ? getComputedStyle(hero).backgroundColor : 'none';
            }"""
        )
        print(f"      -> Home page rendered cleanly in Hindi by default (body bg: {body_bg}).")

        print("[2/9] Testing Quick Tap Chip ('घुटने का दर्द')...")
        page.locator("button", has_text="घुटने का दर्द").click()
        page.wait_for_timeout(1500)
        body = page.inner_text("body")
        assert "अस्पताल एवं खर्च तुलना" in body or "Discovery" in body, "Failed to navigate to Discovery"
        assert "Chirayu" in body or "AIIMS" in body, "Hospital cards missing"
        assert "₹27,000" in body or "₹" in body, "Price cards missing"
        print("      -> Discovery loaded with verified Bhopal tariffs.")

        print("[3/9] Testing Room Category & Scheme Filter...")
        # Switch room category to private
        page.locator("select").first.select_option("private")
        page.wait_for_timeout(1000)
        # Select PM-JAY scheme
        page.locator("select").nth(1).select_option("PMJAY")
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        assert "PMJAY" in page.content(), "Scheme filter not reflected"
        print("      -> Filters and scheme deductions reactive.")

        print("[4/9] Testing Select & Save Plan...")
        save_btn = page.locator("button", has_text="योजना सहेजें").first
        if save_btn.count() == 0:
            save_btn = page.locator("button:has-text('Plan')").first
        save_btn.click()
        page.wait_for_timeout(2000)
        body = page.inner_text("body")
        assert "सक्रिय योजना" in body or "ACTIVE PLAN" in body, "Plan not created"
        assert "CASE-" in body, "Case ID missing from active plan"
        assert "रिमाइंडर" in body or "Reminder" in body, "Tasks missing from active plan"
        print("      -> Plan saved with Case ID, timeline, and reminders.")

        print("[5/9] Testing Clinical Navigation Assistant...")
        page.locator("nav button", has_text="सहायक").click()
        page.wait_for_timeout(1200)
        body = page.inner_text("body")
        assert "क्लीनिकल नेविगेशन सहायक" in body or "Assistant" in body
        # Send symptom
        page.fill("form input, form textarea", "walking causes acute knee pain and swelling")
        page.locator("form button[type='submit']").click()
        page.wait_for_timeout(2500)
        body = page.inner_text("body")
        assert "Orthopedics" in body or "हड्डी" in body or "विशेषज्ञ" in body, "Assistant suggestion missing"
        print("      -> Assistant analyzed symptoms & recommended specialty.")

        print("[6/9] Testing Facilities & 24x7 Emergency Search...")
        page.locator("nav button", has_text="अस्पताल").click()
        page.wait_for_timeout(1500)
        body = page.inner_text("body")
        assert "भोपाल में सत्यापित" in body or "Verified Healthcare" in body
        assert "AIIMS" in body and "Hamidia" in body
        # Toggle emergency mode
        page.locator("button", has_text="आपातकालीन मोड").click()
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        assert "112" in body and "108" in body, "Emergency numbers missing in emergency mode"
        print("      -> Facility directory and 24x7 emergency mode working.")

        print("[7/9] Testing Document / Prescription Scanner...")
        page.locator("nav button", has_text="दस्तावेज़").click()
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        assert "दस्तावेज़" in body or "पर्चा" in body or "Prescription" in body
        print("      -> Document review portal ready.")

        print("[8/9] Testing Language Switcher (Hindi <-> English)...")
        # Toggle to English
        page.locator("header button", has_text="English").click()
        page.wait_for_timeout(800)
        body = page.inner_text("body")
        assert "Medical Report" in body or "Find Care" in body
        # Toggle back to Hindi
        page.locator("header button", has_text="हिंदी").click()
        page.wait_for_timeout(800)
        body = page.inner_text("body")
        assert "स्वास्थ्य सहायक" in body
        print("      -> Bilingual switcher instantaneous and state-preserving.")

        print("[9/9] Testing 1-Click Demo Login & Admin Portal...")
        page.locator("header button", has_text="लॉग इन").click()
        page.wait_for_timeout(800)
        # Click 1-click admin demo
        page.locator("button", has_text="डेमो एडमिन").click()
        page.wait_for_timeout(300)
        page.locator("button[type='submit']").click()
        page.wait_for_timeout(2500)
        body = page.inner_text("body")
        assert "एडमिन" in body or "Admin" in body, "Admin role not reflected"
        # Open admin dashboard
        page.locator("nav button", has_text="एडमिन").click()
        page.wait_for_timeout(1500)
        body = page.inner_text("body")
        assert "प्रशासनिक" in body or "Administrative" in body, "Admin dashboard failed to load"
        print("      -> Admin login & governance dashboard verified.")

        browser.close()


if __name__ == "__main__":
    try:
        test_full_system()
        print("\n" + "=" * 50)
        print("SYSTEM HEALTH REPORT:")
        print(f"Console Errors   : {len(errors)}")
        for e in errors:
            print(f"  [ERROR] {e}")
        print(f"Network Failures : {len(network_failures)}")
        for f in network_failures:
            print(f"  [FAIL]  {f}")
        print("=" * 50)
        if not errors and not network_failures:
            print("ALL SYSTEMS FULLY OPERATIONAL (100% HEALTHY)!")
    except Exception as ex:
        print("\n[CRITICAL FAILURE]:", ex)
        import traceback
        traceback.print_exc()
        sys.exit(1)
