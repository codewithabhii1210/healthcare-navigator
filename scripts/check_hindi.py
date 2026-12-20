#!/usr/bin/env python3
"""Verify Hindi mode actually translates every page."""
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://localhost:5173"
errors = []

# English phrases that must NOT appear (after translation) on each page in hi mode
HI_FORBIDDEN = {
    "home": ["Patient Dashboard", "Choose How to Start", "Describe my symptoms", "Find Emergency Centers"],
    "discovery": ["Target Budget", "Room Category", "Scheme Screening", "Select & Save Plan", "Gross Typical Cost"],
    "assistant": ["Clinical Navigation Assistant", "Informational only", "Analyzing symptoms"],
    "nearby": ["Verified Healthcare Facilities in Bhopal", "Emergency Mode", "Use My Location", "Call Facility"],
    "admin": ["Administrative Control Center", "Reliability Review Queue", "Facilities Catalog", "Refresh View"],
}
HI_EXPECTED = {
    "home": ["होम", "सहायक", "सेवा खोजें"],
    "discovery": ["लक्षित बजट", "कमरा वर्ग", "योजना लाभ", "योजना सहेजें"],
    "assistant": ["क्लीनिकल नेविगेशन सहायक"],
    "nearby": ["भोपाल में सत्यापित", "आपातकालीन मोड", "मेरा स्थान"],
    "admin": ["प्रशासनिक नियंत्रण केंद्र", "विश्वसनीयता समीक्षा कतार"],
}


def txt(page):
    try:
        return page.inner_text("body")
    except Exception as ex:
        return f"<err {ex}>"


def check(name, body, forbidden, expected):
    bad = [f for f in forbidden if f in body]
    good = [g for g in expected if g in body]
    status = "OK" if not bad and good else "FAIL"
    print(f"[{status}] {name}")
    if bad:
        print(f"    still English: {bad}")
    if not good:
        print(f"    missing Hindi: {expected}")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
    page.on("console", lambda m: errors.append(f"{m.text} ({page.url})") if m.type == "error" else None)
    page.on("response", lambda r: errors.append(f"HTTP {r.status} {r.url}") if r.status >= 400 else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

    page.goto(BASE, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(600)

    # Ensure in Hindi mode
    if page.locator("button[aria-label*='Hindi']").count() > 0:
        page.click("button[aria-label*='Hindi']")
        page.wait_for_timeout(400)
    body = txt(page)
    print("LOGIN/HOME hi:", "स्वास्थ्य सहायक" in body)

    # Guest button if on login page
    if page.locator("button:has-text('अतिथि')").count() > 0:
        page.click("button:has-text('अतिथि')")
        page.wait_for_timeout(900)

    # Home
    body = txt(page)
    check("home", body, HI_FORBIDDEN["home"], HI_EXPECTED["home"])

    # Discovery
    page.click("nav button:has-text('सेवा खोजें')")
    page.wait_for_timeout(1500)
    body = txt(page)
    check("discovery", body, HI_FORBIDDEN["discovery"], HI_EXPECTED["discovery"])

    # Assistant
    page.click("nav button:has-text('सहायक')")
    page.wait_for_timeout(900)
    body = txt(page)
    check("assistant", body, HI_FORBIDDEN["assistant"], HI_EXPECTED["assistant"])

    # Nearby
    page.click("nav button:has-text('अस्पताल')")
    page.wait_for_timeout(1500)
    body = txt(page)
    check("nearby", body, HI_FORBIDDEN["nearby"], HI_EXPECTED["nearby"])

    # Admin: log in first
    page.goto(BASE, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(600)
    try:
        if page.locator("button:has-text('लॉग इन')").count() > 0:
            page.locator("button:has-text('लॉग इन')").first.click()
            page.wait_for_timeout(600)
        page.click("button:has-text('व्यवस्थापक पोर्टल')", timeout=4000)
        page.fill("form input[type='password']", "AdminSecurePass2026!")
        page.fill("form input:not([type='password']):not([type='checkbox']):not([type='submit'])", "admin@navigator.local")
        page.click("button[type='submit']")
        page.wait_for_timeout(2500)
        page.click("nav button:has-text('एडमिन')")
        page.wait_for_timeout(1800)
        body = txt(page)
        check("admin", body, HI_FORBIDDEN["admin"], HI_EXPECTED["admin"])
    except Exception as ex:
        print("ADMIN STEP FAILED:", ex)

    print("\nCONSOLE ERRORS:")
    for e in errors:
        print(" -", e)
    if not errors:
        print(" (none)")
    browser.close()
