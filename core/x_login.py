import os
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "x_user_data"))

def setup_login():
    os.makedirs(USER_DATA_DIR, exist_ok=True)
    print("\n[SETUP] Opening browser for one-time X login...")
    print("[ACTION] Log in to your X (Twitter) account now in the opened browser.")
    print("[ACTION] Once your home feed appears, simply close the browser window to persist cookies.\n")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=False,
            viewport={"width": 1280, "height": 800},
            args=["--disable-blink-features=AutomationControlled"]
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://x.com/login")

        try:
            page.wait_for_timeout(300000)
        except Exception:
            pass
        context.close()

    print("[SUCCESS] Session saved in x_user_data.")

if __name__ == "__main__":
    setup_login()
