#!/usr/bin/env python3
"""Exercise every page of the running app and report all console/page errors.

Selectors accept BOTH Hindi and English labels (the app defaults to Hindi now).
"""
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


def click_any(page, *labels, selector="button"):
    """Click the first visible button matching ANY of the given labels."""
    last_exc = None
    for label in labels:
        try:
            page.locator(f"{selector}:visible", has_text=label).first.click(timeout=4000)
            return
        except Exception as ex:
            last_exc = ex
    raise last_exc or RuntimeError(f"no label matched: {labels}")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    hook(page, "main")

    page.goto(BASE, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(800)

    # --- Admin login (drawer: header login -> admin tab -> demo creds) ---
    step(
        page,
        "ADMIN LOGIN",
        lambda: (
            click_any(page, "लॉग इन", "Sign In", "लॉग इन करें", selector="header button"),
            page.wait_for_timeout(500),
            click_any(page, "व्यवस्थापक", "Admin", selector="button"),
            page.wait_for_timeout(300),
            page.fill("form input[type='password']", "AdminSecurePass2026!"),
            page.fill(
                "form input:not([type='password']):not([type='checkbox']):not([type='submit'])",
                "admin@navigator.local",
            ),
            page.click("button[type='submit']"),
            page.wait_for_timeout(2500),
        ),
    )

    # --- Walk nav buttons (Hindi default, English fallback) ---
    for hi, en in [
        ("होम", "Home"),
        ("सहायक", "Assistant"),
        ("सेवा खोजें", "Find Care"),
        ("अस्पताल", "Facilities"),
    ]:
        step(page, f"NAV {hi}", lambda a=hi, b=en: click_any(page, a, b, selector="nav button"))

    # --- Admin dashboard ---
    step(page, "ADMIN DASH", lambda: click_any(page, "एडमिन", "Admin", selector="nav button"))

    # --- Discovery full flow: search knee replacement ---
    step(page, "TO DISCOVERY", lambda: click_any(page, "सेवा खोजें", "Find Care", selector="nav button"))

    def do_search():
        box = page.locator("input[placeholder*='घुटना'], input[placeholder*='Knee']").first
        box.fill("घुटना प्रत्यारोपण")
        box.press("Enter")
        page.wait_for_timeout(2000)

    step(page, "SEARCH TKR", do_search)

    # --- Assistant ---
    step(page, "ASSISTANT", lambda: click_any(page, "सहायक", "Assistant", selector="nav button"))

    def send_symptom():
        page.fill(
            "textarea, input[placeholder*='लक्षण'], input[placeholder*='symptoms']",
            "knee pain when walking",
        )
        page.locator("form button[type='submit']").first.click(timeout=5000)
        page.wait_for_timeout(2500)

    step(page, "SEND SYMPTOM", send_symptom)

    # --- Nearby care ---
    step(page, "NEARBY", lambda: click_any(page, "अस्पताल", "Facilities", selector="nav button"))

    # --- Language switch (Hindi default -> English -> back to Hindi) ---
    step(page, "SWITCH EN", lambda: click_any(page, "English", selector="header button"))
    step(page, "SWITCH HI", lambda: click_any(page, "हिंदी", selector="header button"))

    print("\n================ ALL ERRORS ================")
    if not errors:
        print("(none)")
    for e in errors:
        print(e)

    browser.close()
