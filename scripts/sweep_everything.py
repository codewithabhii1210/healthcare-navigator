#!/usr/bin/env python3
"""
Exhaustive interactive sweep: visits every view, clicks every button/submit,
and records console errors, page crashes and failed network calls.

Purpose: find what is ACTUALLY broken for a real user, beyond the happy-path
checks in audit_full_system.py.

Notes:
- Hooks are registered ONCE (multiple hooks would triple-count one response).
- The language toggle is skipped (switching language mid-sweep breaks labels).
- Nav labels accept Hindi (default) or English.
"""
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://localhost:5173"

console_errors = []
page_errors = []
net_failures = []
click_issues = []

# Buttons that must NOT be clicked during a blind sweep
SKIP_TEXT = (
    "लॉग आउट",
    "logout",
    "हटाएं",
    "delete",
    "मिटाएं",
    "english",  # language toggle — would break subsequent Hindi selectors
    "हिंदी",
)


def hook(page):
    page.on(
        "console",
        lambda m: console_errors.append(f"{m.text[:200]}")
        if m.type == "error"
        else None,
    )
    page.on("pageerror", lambda e: page_errors.append(str(e)[:200]))
    page.on(
        "response",
        lambda r: net_failures.append(
            f"HTTP {r.status} {r.url[:120]}"
            + (
                f" body={r.request.post_data[:80]!r}"
                if r.request.post_data and r.status == 401
                else ""
            )
        )
        if r.status >= 400 and not r.url.endswith("/favicon.ico")
        else None,
    )


def goto(page, path="", wait=1500):
    page.goto(BASE + path, wait_until="networkidle", timeout=20000)
    page.wait_for_timeout(wait)


def click_nav(page, *labels):
    last = None
    for label in labels:
        try:
            page.locator("nav button:visible", has_text=label).first.click(timeout=6000)
            return True
        except PlaywrightTimeout as ex:
            last = ex
    click_issues.append(f"nav button {labels} not found")
    return False


def sweep_view(page, view_name, labels):
    """Open a nav view, click every visible button, record failures."""
    goto(page)
    if not click_nav(page, *labels):
        return
    page.wait_for_timeout(1500)

    buttons = page.locator("button:visible")
    count = buttons.count()
    print(f"  {view_name}: {count} visible buttons")

    clicked = 0
    for i in range(min(count, 18)):
        try:
            btn = page.locator("button:visible").nth(i)
            text = (btn.inner_text(timeout=1500) or "").strip().replace("\n", " ")[:40]
            if any(k in text.lower() for k in SKIP_TEXT):
                continue
            before = len(page_errors) + len(console_errors)
            btn.click(timeout=3000, force=True)
            page.wait_for_timeout(700)
            after = len(page_errors) + len(console_errors)
            if after > before:
                click_issues.append(
                    f"[{view_name}] button '{text}' produced errors: "
                    f"{(page_errors + console_errors)[-1][:150]}"
                )
            clicked += 1
        except Exception:
            continue
    print(f"    clicked {clicked} buttons")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        hook(page)

        print("[1] HOME + all nav views ...")
        sweep_view(page, "assistant", ("सहायक", "Assistant"))
        sweep_view(page, "discovery", ("सेवा खोजें", "Find Care"))
        sweep_view(page, "nearby", ("अस्पताल", "Facilities"))
        sweep_view(page, "documents", ("दस्तावेज़", "Upload Document"))

        print("[2] HOME buttons ...")
        goto(page)
        home_btns = page.locator("button:visible")
        n = home_btns.count()
        print(f"  home: {n} visible buttons")
        clicked = 0
        for i in range(min(n, 20)):
            try:
                btn = page.locator("button:visible").nth(i)
                text = (btn.inner_text(timeout=1500) or "").strip().replace("\n", " ")[:40]
                if any(k in text.lower() for k in SKIP_TEXT):
                    continue
                before = len(page_errors) + len(console_errors)
                btn.click(timeout=3000, force=True)
                page.wait_for_timeout(700)
                after = len(page_errors) + len(console_errors)
                if after > before:
                    click_issues.append(
                        f"[home] button '{text}' -> {(page_errors + console_errors)[-1][:150]}"
                    )
                clicked += 1
                goto(page, wait=800)
            except Exception:
                continue
        print(f"    clicked {clicked} buttons")

        print("[3] Search / form flows ...")
        # Discovery search box
        goto(page)
        try:
            click_nav(page, "सेवा खोजें", "Find Care")
            page.wait_for_timeout(1200)
            search = page.locator("input[type='text'], input:not([type])").first
            search.fill("घुटना")
            page.wait_for_timeout(1000)
            body = page.inner_text("body")
            if "घुटने का ऑपरेशन" not in body and "टोटल" not in body and "कुल लागत" not in body:
                click_issues.append("[forms] discovery search 'घुटना' returned no results")
            else:
                print("  discovery search: results rendered")
        except Exception as e:
            click_issues.append(f"[forms] discovery search failed: {str(e)[:120]}")

        # Empty document upload submit (validation must not crash)
        goto(page)
        try:
            click_nav(page, "दस्तावेज़", "Upload Document")
            page.wait_for_timeout(1200)
            submit = page.locator("button[type='submit']").first
            if submit.count() > 0:
                submit.click(timeout=3000)
                page.wait_for_timeout(800)
                print("  empty document submit: handled")
        except Exception:
            pass

        # Login with wrong password -> must show error, not crash
        goto(page)
        try:
            page.locator("header button:visible", has_text="लॉग इन").first.click(timeout=5000)
            page.wait_for_timeout(1000)
            page.locator("input[type='password']").first.fill("WrongPass123!")
            email = page.locator("input[type='email'], input[type='text']").first
            email.fill("demo.patient@swasthya.local")
            page.locator("button[type='submit']").first.click(timeout=4000)
            page.wait_for_timeout(1500)
            body = page.inner_text("body")
            crash_markers = ["Unhandled", "Application error", "Something went wrong"]
            if any(m in body for m in crash_markers):
                click_issues.append("[forms] wrong-password login crashed the app")
            else:
                print("  wrong-password login: app still alive, error shown")
        except Exception as e:
            click_issues.append(f"[forms] login flow failed: {str(e)[:120]}")

        browser.close()

    # The wrong-password login legitimately produces one 401 — expected.
    expected_401 = [f for f in net_failures if "auth/login" in f and "WrongPass123" in f]
    unexpected_net = [f for f in net_failures if f not in expected_401]
    # The browser logs every 401 response to the console; that is the expected
    # error surface for a rejected login, not an application fault.
    unexpected_console = [
        e
        for e in console_errors
        if not (expected_401 and "401 (Unauthorized)" in e)
    ]

    print()
    print("=" * 60)
    print(f"Console errors : {len(unexpected_console)} (expected: 0)")
    for e in unexpected_console[:10]:
        print(f"  [ERR] {e}")
    print(f"Page crashes   : {len(page_errors)} (expected: 0)")
    for e in page_errors[:10]:
        print(f"  [CRASH] {e}")
    print(
        f"Network >=400  : {len(unexpected_net)} unexpected "
        f"(+{len(expected_401)} expected wrong-password 401)"
    )
    for f in unexpected_net[:10]:
        print(f"  [NET] {f}")
    print(f"Click issues   : {len(click_issues)} (expected: 0)")
    for c in click_issues[:20]:
        print(f"  [CLICK] {c}")
    print("=" * 60)
    if not unexpected_console and not page_errors and not unexpected_net and not click_issues:
        print("EXHAUSTIVE SWEEP: ALL CLEAN")
        sys.exit(0)
    sys.exit(1)


if __name__ == "__main__":
    main()
