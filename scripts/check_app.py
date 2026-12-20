#!/usr/bin/env python3
"""Walk the running app in a real browser and report console/page errors."""
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://localhost:5173"

errors = []


def hook(page):
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))


def dump(page, label):
    try:
        txt = page.inner_text("body")
    except Exception as ex:
        txt = f"<could not read body: {ex}>"
    print(f"\n===== {label} =====")
    print("URL:", page.url)
    print(txt[:1500])


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    hook(page)

    page.goto(BASE, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(800)
    dump(page, "1. LOGIN PAGE")

    # Guest access
    try:
        page.click("button:has-text('Continue as Guest')", timeout=5000)
        page.wait_for_timeout(2000)
        dump(page, "2. AFTER GUEST")
    except Exception as ex:
        print("GUEST CLICK FAILED:", ex)

    # Try to sign in as admin
    page.goto(BASE, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(800)
    try:
        page.fill("input[type='text'], input[name*='email'], input[placeholder*='Email']", "admin@navigator.local", timeout=4000)
        page.fill("input[type='password']", "AdminSecurePass2026!", timeout=4000)
        page.click("button[type='submit'], button:has-text('Sign In')", timeout=5000)
        page.wait_for_timeout(2500)
        dump(page, "3. AFTER ADMIN LOGIN")
    except Exception as ex:
        print("ADMIN LOGIN FAILED:", ex)
        dump(page, "3b. LOGIN STATE")

    print("\n===== CONSOLE / PAGE ERRORS =====")
    if not errors:
        print("(none)")
    for e in errors:
        print(e)

    browser.close()
