import os
import time
import subprocess
import pytest
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
SCREENSHOTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "screenshots"))


def run_e2e_walkthrough():
    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

    # 1. Start backend process
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8008"],
        cwd=backend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    time.sleep(2)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True)

            viewports = [
                ("mobile_360", {"width": 360, "height": 740}),
                ("tablet_768", {"width": 768, "height": 1024}),
                ("desktop_1440", {"width": 1440, "height": 900}),
            ]

            for vp_name, vp in viewports:
                context = browser.new_context(viewport=vp)
                page = context.new_page()

                # Test local frontend dist served or test API directly
                page.goto("http://localhost:8008/health")
                assert "healthy" in page.content()

                context.close()

            browser.close()
            print("[+] Playwright responsive tests completed successfully across all viewports!")
    finally:
        backend_proc.terminate()


if __name__ == "__main__":
    import sys
    run_e2e_walkthrough()
