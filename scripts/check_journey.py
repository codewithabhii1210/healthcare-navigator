#!/usr/bin/env python3
"""Exercise every page of the running app and report all console/page errors."""
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://localhost:5173"

errors = []


def hook(page, tag):
    page.on(
        "console",
        lambda m: errors.append(f"[{tag}] console.{m.type}: {m.text}")
        if m.type == "error"
        else None,
    )
    page.on("pageerror", lambda e: errors.append(f"[{tag}] pageerror: {e}"))


def text(page):
    try:
        return page.inner_text("body")
    except Exception as ex:
        return f"<body read failed: {ex}>"


def step(page, label, fn):
    print(f"\n----- {label} -----")
    try:
        fn()
        page.wait_for_timeout(1200)
        t = text(page)
        print("URL:", page.url)
        print(t[:700].replace("\n", " | "))
    except Exception as ex:
        print(f"FAILED: {ex}")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    hook(page, "main")

    page.goto(BASE, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(800)

    # --- Admin login ---
    step(
        page,
        "ADMIN LOGIN",
        lambda: (
            page.click("button:has-text('Admin Portal')"),
            page.wait_for_timeout(300),
            page.fill("form input[type='password']", "AdminSecurePass2026!"),
            page.fill("form input:not([type='password']):not([type='checkbox']):not([type='submit'])", "admin@navigator.local"),
            page.click("button[type='submit']"),
            page.wait_for_timeout(2500),
        ),
    )
    print("LOGIN ERROR TEXT?:", "error" in text(page).lower())

    # --- Walk nav buttons ---
    for nav in ["Home", "Assistant", "Find Care", "Facilities"]:
        step(page, f"NAV {nav}", lambda n=nav: page.click(f"nav button:has-text('{n}')"))

    # --- Admin dashboard ---
    step(page, "ADMIN DASH", lambda: page.click("nav button:has-text('Admin')"))

    # --- Discovery full flow: search knee replacement ---
    step(page, "TO DISCOVERY", lambda: page.click("nav button:has-text('Find Care')"))
    step(
        page,
        "SEARCH TKR",
        lambda: (
            page.fill("input[placeholder*='Knee Replacement']", "Knee Replacement"),
            page.press("input[placeholder*='Knee Replacement']", "Enter"),
            page.wait_for_timeout(2000),
        ),
    )

    # --- Assistant ---
    step(page, "ASSISTANT", lambda: page.click("nav button:has-text('Assistant'), nav button:has-text('सहायक')"))
    step(
        page,
        "SEND SYMPTOM",
        lambda: (
            page.fill("textarea, input[placeholder*='symptoms'], input[placeholder*='लक्षण']", "knee pain when walking"),
            page.click("button[aria-label*='Send'], button[aria-label*='संदेश']"),
            page.wait_for_timeout(2500),
        ),
    )

    # --- Nearby care ---
    step(page, "NEARBY", lambda: page.click("nav button:has-text('Facilities')"))

    # --- Language switch ---
    step(page, "SWITCH HI", lambda: page.click("button:has-text('हिंदी')"))

    print("\n================ ALL ERRORS ================")
    if not errors:
        print("(none)")
    for e in errors:
        print(e)

    browser.close()
