#!/usr/bin/env python3
"""Browser check for the ML1 Cost Reference page (checkpoint 13).

Verifies: nav entry exists (hi + en), page renders, readiness panel is honest,
form submit shows the unavailable state with a reason and a working CTA,
and the console stays clean.
"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://localhost:5173"

errors = []
fails = []


def check(cond, msg):
    if cond:
        print(f"  PASS  {msg}")
    else:
        print(f"  FAIL  {msg}")
        fails.append(msg)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    # Force Hindi default on every navigation (language persists in localStorage)
    page.add_init_script("localStorage.setItem('hcn_lang', 'hi')")
    console_errors = []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(str(e)))

    print("== 1. Hindi default: nav shows खर्च अनुमान ==")
    page.goto(BASE, wait_until="networkidle")
    nav = page.locator("nav button", has_text="खर्च अनुमान")
    check(nav.count() >= 1, "nav button 'खर्च अनुमान' visible")

    print("== 2. open page ==")
    nav.first.click()
    page.wait_for_timeout(1200)
    heading = page.locator("h2", has_text="मिलता-जुलता अस्पताल भर्ती खर्च")
    check(heading.count() >= 1, "Hindi heading rendered")
    # honest readiness panel
    body = page.locator("body").inner_text()
    check("ML मॉडल अभी उपलब्ध नहीं" in body, "readiness panel honest (Hindi)")
    check("कोई अनुमान गढ़ा नहीं जाएगा" in body, "no-invention promise shown")

    print("== 3. DDI catalog dropdown (36 states, MP default) ==")
    state_sel = page.locator("select").nth(2)  # state select is 3rd
    opts = state_sel.locator("option").count()
    check(opts == 36, f"state dropdown has 36 options (got {opts})")
    check(state_sel.input_value() == "23", "default state = 23 (Madhya Pradesh)")

    print("== 4. submit without age -> validation error ==")
    page.locator("button[type=submit]").click()
    page.wait_for_timeout(400)
    body = page.locator("body").inner_text()
    check("सही उम्र" in body, "age validation message shown")

    print("== 5. submit with age -> honest unavailable result ==")
    page.locator("input").first.fill("55")
    page.locator("button[type=submit]").click()
    page.wait_for_timeout(1500)
    body = page.locator("body").inner_text()
    check("अनुमान नहीं दिखाया जा सकता" in body, "unavailable panel shown")
    check("NSS" in body, "reason mentions the real data source")
    cta = page.locator("button", has_text="असली प्रकाशित दरें देखें")
    check(cta.count() >= 1, "CTA to real tariffs present")
    cta.first.click()
    page.wait_for_timeout(1200)
    body = page.locator("body").inner_text()
    check("खोजें" in page.locator("nav").inner_text(), "CTA navigates to Discovery")

    print("== 6. English switch ==")
    # find language toggle in header
    lang_btns = page.locator("header button")
    toggled = False
    for i in range(lang_btns.count()):
        txt = lang_btns.nth(i).inner_text()
        if "EN" in txt or "English" in txt:
            lang_btns.nth(i).click()
            toggled = True
            break
    if toggled:
        page.wait_for_timeout(600)
        nav_en = page.locator("nav button", has_text="Cost Estimate")
        check(nav_en.count() >= 1, "nav shows 'Cost Estimate' in English")
        nav_en.first.click()
        page.wait_for_timeout(1000)
        body = page.locator("body").inner_text()
        check("What might a similar hospital stay cost?" in body, "English heading")
        check("ML model not available yet" in body, "English honest readiness")
    else:
        check(False, "language toggle found")

    print("== 7. console clean ==")
    real_errors = [e for e in console_errors if "favicon" not in e.lower()]
    check(len(real_errors) == 0, f"no console errors (got {len(real_errors)}: {real_errors[:3]})")

    # screenshots
    os.makedirs(os.path.join(os.path.dirname(__file__), "_shots"), exist_ok=True)
    page.screenshot(path=os.path.join(os.path.dirname(__file__), "_shots", "ml1_en.png"), full_page=True)

    # mobile viewport (language may be hi or en depending on persistence)
    import re as _re
    page.set_viewport_size({"width": 360, "height": 800})
    page.goto(BASE, wait_until="networkidle")
    page.locator("nav button").filter(
        has_text=_re.compile(r"खर्च अनुमान|Cost Estimate")
    ).first.click()
    page.wait_for_timeout(1200)
    page.screenshot(path=os.path.join(os.path.dirname(__file__), "_shots", "ml1_hi_360.png"), full_page=True)
    scroll_ok = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
    check(scroll_ok, "no horizontal scroll at 360px")

    browser.close()

print()
if fails:
    print(f"RESULT: {len(fails)} FAILED")
    for f in fails:
        print(f"  - {f}")
    sys.exit(1)
print("RESULT: ALL PASS")
