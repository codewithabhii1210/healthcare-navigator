#!/usr/bin/env python3
"""E2E: chat turn -> MongoDB secondary store -> history endpoint -> reload restore."""
import sys, io, re, json, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://localhost:5173"
fails = []


def check(cond, msg):
    print(f"  {'PASS' if cond else 'FAIL'}  {msg}")
    if not cond:
        fails.append(msg)


def get(url):
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.add_init_script("localStorage.setItem('hcn_lang', 'hi')")
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

    print("== 1. open assistant, send a message ==")
    page.goto(BASE, wait_until="networkidle")
    page.locator("nav button").filter(has_text=re.compile("सहायक|Assistant")).first.click()
    page.wait_for_timeout(1200)
    page.locator("form input").first.fill("Test message: kamar dard")
    page.locator("form button[type=submit]").click()
    page.wait_for_timeout(2500)
    body = page.locator("body").inner_text()
    check("kamar dard" in body, "message rendered in chat")

    print("== 2. session id exists and history endpoint returns the turn ==")
    sid = page.evaluate("sessionStorage.getItem('hcn_chat_session')")
    check(bool(sid), f"session id generated ({str(sid)[:12]}...)")
    hist = get(f"http://127.0.0.1:8000/api/v1/assistant/history/{sid}")
    print(f"    store={hist['store']} messages={len(hist['messages'])}")
    check(hist["store"] == "mongodb", "store reports mongodb (Atlas connected)")
    contents = [m["content"] for m in hist["messages"]]
    check(any("kamar dard" in c for c in contents), "user turn persisted in Atlas")
    check(any("सहायक" in c or "assistant" in c.lower() or len(c) > 20 for c in contents),
          "assistant reply persisted")

    print("== 3. reload -> conversation restored + badge ==")
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(1000)
    page.locator("nav button").filter(has_text=re.compile("सहायक|Assistant")).first.click()
    page.wait_for_timeout(2500)
    body = page.locator("body").inner_text()
    check("kamar dard" in body, "conversation restored after reload")
    badge = page.locator("text=बातचीत बहाल")
    check(badge.count() >= 1, "restored badge visible (Hindi)")

    print("== 4. no console errors ==")
    real = [e for e in errors if "favicon" not in e.lower()]
    check(len(real) == 0, f"console clean ({len(real)})")

    browser.close()

print()
if fails:
    print(f"RESULT: {len(fails)} FAILED")
    sys.exit(1)
print("RESULT: ALL PASS")
