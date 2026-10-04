import sys
import os
import time
from playwright.sync_api import sync_playwright

AUTH_PATH = "C:/x_agent/x_auth.json"

def sync():
    print("[*] Connecting to live Brave instance on port 9222...")
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
            contexts = browser.contexts
            if not contexts:
                print("[ERROR] No browser context found in Brave.")
                return False
            
            context = contexts[0]
            pages = context.pages
            page = pages[0] if pages else context.new_page()

            print(f"[*] Connected. Active page URL: {page.url}")
            
            if "x.com" not in page.url and "twitter.com" not in page.url:
                print("[*] Navigating active tab to x.com/home to read session cookies...")
                page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(3000)

            # Export authentication storage state
            context.storage_state(path=AUTH_PATH)
            print(f"[SUCCESS] Exported auth session -> {AUTH_PATH}")
            return True
        except Exception as e:
            print(f"[FAIL] Error syncing session: {e}")
            return False

if __name__ == "__main__":
    success = sync()
    sys.exit(0 if success else 1)
