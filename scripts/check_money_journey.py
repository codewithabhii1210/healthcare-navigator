#!/usr/bin/env python3
"""Deep test of the core money journey: search -> estimate -> compare -> save plan."""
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
        lambda m: errors.append(f"[{tag}] {m.type}: {m.text}") if m.type == "error" else None,
    )
    page.on("pageerror", lambda e: errors.append(f"[{tag}] pageerror: {e}"))


def txt(page):
    try:
        return page.inner_text("body")
    except Exception as ex:
        return f"<err {ex}>"


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
    hook(page, "journey")

    page.goto(BASE, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(600)

    # Guest
    page.click("button:has-text('Continue as Guest')")
    page.wait_for_timeout(800)
    print("== GUEST HOME OK ==")

    # Discovery
    page.click("nav button:has-text('Find Care')")
    page.wait_for_timeout(1500)
    t = txt(page)
    print("== DISCOVERY LOADED ==", "Total Knee Replacement" in t)

    # Set budget
    try:
        budget = page.locator("input[inputmode='numeric'], input[type='number']").first
        budget.fill("30000")
        page.wait_for_timeout(300)
        print("== BUDGET SET ==")
    except Exception as ex:
        print("BUDGET FAIL:", ex)

    # Pick scheme (PM-JAY)
    try:
        page.click("text=Ayushman Bharat (PM-JAY) Card", timeout=3000)
        page.wait_for_timeout(300)
        print("== PM-JAY SELECTED ==")
    except Exception as ex:
        print("SCHEME SELECT FAIL:", ex)

    # Trigger search / estimate
    try:
        btn = page.locator("button:has-text('Search'), button:has-text('Get Estimate'), button:has-text('Compare')").first
        print("TRIGGER BUTTON:", btn.inner_text())
        btn.click()
        page.wait_for_timeout(3500)
    except Exception as ex:
        print("TRIGGER FAIL:", ex)

    t = txt(page)
    print("== AFTER SEARCH ==")
    print(t[:2500])

    # Look for estimate numbers (Rs amounts)
    import re
    amounts = re.findall(r"₹\s?[\d,]+", t)
    print("AMOUNTS FOUND:", amounts[:20])

    # Look for save plan button
    try:
        save = page.locator("button:has-text('Save'), button:has-text('Plan'), button:has-text('Accept')").first
        print("SAVE BTN:", save.inner_text())
        save.click()
        page.wait_for_timeout(2500)
        print("== AFTER SAVE ==")
        print(txt(page)[:1500])
    except Exception as ex:
        print("SAVE FAIL:", ex)

    print("\n==== ERRORS ====")
    print("\n".join(errors) if errors else "(none)")
    browser.close()
