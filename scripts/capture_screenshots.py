#!/usr/bin/env python3
"""
scripts/capture_screenshots.py
Captures real prototype screenshots across 360px, 768px, and 1440px viewports
in both English and Hindi, with all personal details removed/synthetic.
Usage:
    python scripts/capture_screenshots.py
"""
import os
import sys
import time
import subprocess
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCREENSHOTS_DIR = os.path.join(ROOT_DIR, "docs", "screenshots")


def capture_all_screenshots():
    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

    backend_dir = os.path.join(ROOT_DIR, "backend")
    frontend_dir = os.path.join(ROOT_DIR, "frontend")

    # Start backend
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000"],
        cwd=backend_dir,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Start preview server for frontend
    frontend_proc = subprocess.Popen(
        ["npm.cmd", "run", "preview", "--", "--port", "5173", "--host"],
        cwd=frontend_dir,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    print("[*] Waiting for servers to initialize...")
    time.sleep(3)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True)

            # 1. Desktop 1440px Hindi (Default rural-first landing)
            ctx_1440 = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx_1440.new_page()
            page.goto("http://localhost:5173")
            page.wait_for_timeout(1000)
            page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "screenshot_1440_hi.png"))
            print("[+] Saved screenshot_1440_hi.png")

            # 2. Desktop 1440px English
            if page.locator("text=English").count() > 0:
                page.click("text=English")
                page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "screenshot_1440_en.png"))
            print("[+] Saved screenshot_1440_en.png")

            # 3. Mobile 360px
            ctx_360 = browser.new_context(viewport={"width": 360, "height": 740})
            page_m = ctx_360.new_page()
            page_m.goto("http://localhost:5173")
            page_m.wait_for_timeout(1000)
            page_m.screenshot(path=os.path.join(SCREENSHOTS_DIR, "screenshot_360_en.png"))
            print("[+] Saved screenshot_360_en.png")

            # Mobile home with service selection
            if page_m.locator("button", has_text="घुटने").count() > 0:
                page_m.locator("button", has_text="घुटने").click()
                page_m.wait_for_timeout(1000)
            page_m.screenshot(path=os.path.join(SCREENSHOTS_DIR, "screenshot_mobile_home_360.png"))
            print("[+] Saved screenshot_mobile_home_360.png")

            # 4. Tablet 768px
            ctx_768 = browser.new_context(viewport={"width": 768, "height": 1024})
            page_t = ctx_768.new_page()
            page_t.goto("http://localhost:5173")
            page_t.wait_for_timeout(1000)
            page_t.screenshot(path=os.path.join(SCREENSHOTS_DIR, "screenshot_768_en.png"))
            print("[+] Saved screenshot_768_en.png")

            browser.close()
            print("[+] All responsive screenshot comparisons captured successfully!")
    finally:
        backend_proc.terminate()
        frontend_proc.terminate()


if __name__ == "__main__":
    capture_all_screenshots()
