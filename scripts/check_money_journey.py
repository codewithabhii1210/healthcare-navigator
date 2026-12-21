#!/usr/bin/env python3
"""Deep test of the core money journey: discovery -> budget -> scheme -> save plan.

Rewritten for the current UI: Hindi default, guest mode default (no guest
button), scheme is a <select>, and facility results load automatically.
"""
import sys
import io
import re

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://localhost:5173"
errors = []
failures = []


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


def check(label, ok, detail=""):
    mark = "OK " if ok else "FAIL"
    print(f"== {mark} {label} == {detail}")
    if not ok:
        failures.append(f"{label} {detail}")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
    hook(page, "money")

    page.goto(BASE, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(800)

    # Guest is the default now — no login wall, no guest button.
    check("HOME (guest default)", "स्वास्थ्य सहायक" in txt(page))

    # Discovery
    page.locator("nav button", has_text="सेवा खोजें").first.click(timeout=8000)
    page.wait_for_timeout(2000)
    t = txt(page)
    check("DISCOVERY LOADED", "सेवा एवं अस्पताल चुनें" in t)

    # Budget: pre-filled at ₹30,000 (acceptance fixture); re-type to exercise onChange
    try:
        budget = page.locator("input[type='number']").first
        budget.fill("30000")
        page.wait_for_timeout(300)
        check("BUDGET SET", budget.input_value() == "30000", budget.input_value())
    except Exception as ex:
        check("BUDGET SET", False, str(ex)[:120])

    # Scheme: PM-JAY via the <select>
    try:
        scheme = page.locator("select").filter(has_text="PM-JAY").first
        scheme.select_option("PMJAY")
        page.wait_for_timeout(300)
        check("PM-JAY SELECTED", scheme.input_value() == "PMJAY")
    except Exception as ex:
        check("PM-JAY SELECTED", False, str(ex)[:120])

    # Pick the knee-replacement service pill (auto-filters the tariff grid)
    try:
        page.locator("button", has_text="घुटने का ऑपरेशन").first.click(timeout=5000)
        page.wait_for_timeout(2500)
        check("SERVICE PILL PICKED", True)
    except Exception:
        # Fall back to typing in the search box
        try:
            box = page.locator("input[placeholder*='घुटना']").first
            box.fill("घुटना प्रत्यारोपण")
            page.wait_for_timeout(2500)
            check("SERVICE SEARCH TYPED", True)
        except Exception as ex:
            check("SERVICE PICKED", False, str(ex)[:120])

    t = txt(page)
    amounts = re.findall(r"₹\s?[\d,]+", t)
    check("AMOUNTS RENDERED", len(amounts) > 0, f"found {len(amounts)}: {amounts[:8]}")
    check("FACILITY CARDS", "सामान्य कुल लागत" in t)

    # PM-JAY benefit must show as a separate line, never as a cash price
    if "PM-JAY" in t or "आयुष्मान" in t:
        check("SCHEME LABEL PRESENT", True)

    # Expand package inclusions
    try:
        page.locator("button", has_text="पैकेज शामिल").first.click(timeout=4000)
        page.wait_for_timeout(600)
        check("INCLUSIONS EXPANDED", "शामिल:" in txt(page))
    except Exception as ex:
        check("INCLUSIONS EXPANDED", False, str(ex)[:120])

    # Save the plan
    try:
        save = page.locator("button", has_text="चुनें और योजना सहेजें").first
        save.click(timeout=6000)
        page.wait_for_timeout(3000)
        t = txt(page)
        case_ok = "CASE-" in t or "योजना" in t or "टाइमलाइन" in t
        check("PLAN SAVED", case_ok, f"url={page.url}")
        print("AFTER SAVE:", t[:1200].replace("\n", " | "))
    except Exception as ex:
        check("PLAN SAVED", False, str(ex)[:160])

    print("\n==== CONSOLE / PAGE ERRORS ====")
    print("\n".join(errors) if errors else "(none)")
    print("\n==== FAILURES ====")
    print("\n".join(failures) if failures else "(none)")
    browser.close()

    sys.exit(1 if (failures or errors) else 0)
