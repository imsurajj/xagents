import sys
import os
import time
import json
import random
import subprocess
import requests

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from core.x_engine import process_feed, init_db, AUTH_FILE
from playwright.sync_api import sync_playwright

STATUS_FILE = os.path.join(os.path.dirname(__file__), "..", "live_status.json")

def update_live_status(phase: str, detail: str, cooldown_remaining: int = 0):
    payload = {
        "phase": phase,          # "active", "cooldown", "paused"
        "detail": detail,
        "cooldown_remaining": cooldown_remaining,
        "timestamp": time.time()
    }
    try:
        with open(STATUS_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f)
    except Exception:
        pass

def ensure_ollama():
    try:
        if requests.get("http://127.0.0.1:11434/api/tags", timeout=3).status_code == 200:
            return True
    except Exception:
        pass

    try:
        subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(12):
            time.sleep(2)
            try:
                if requests.get("http://127.0.0.1:11434/api/tags", timeout=2).status_code == 200:
                    return True
            except Exception:
                continue
    except Exception:
        pass
    return False

def daemon_loop():
    init_db()
    update_live_status("active", "Autonomous engine initialized. Preparing feed session...")

    while True:
        if not ensure_ollama():
            update_live_status("active", "Waiting for Ollama to serve on port 11434...")
            time.sleep(5)
            continue

        if not os.path.exists(AUTH_FILE):
            update_live_status("paused", "Missing x_auth.json session file.")
            time.sleep(10)
            continue

        batch_target = random.randint(10, 20)
        update_live_status("active", f"Starting batch run (Target: {batch_target} high-impact tweets)...")

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
                )
                context = browser.new_context(
                    storage_state=AUTH_FILE,
                    viewport={"width": 1366, "height": 850},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
                )
                page = context.new_page()

                update_live_status("active", f"Scanning x.com timeline for up to {batch_target} viral posts...")
                process_feed(page, max_actions=batch_target)

                context.close()
                browser.close()
        except Exception as e:
            update_live_status("active", f"Cycle halted with error: {str(e)[:60]}")

        # Cooldown period: 30 to 60 minutes
        cooldown_total = random.randint(1800, 3600)
        while cooldown_total > 0:
            mins = cooldown_total // 60
            secs = cooldown_total % 60
            update_live_status("cooldown", f"Cooldown period active ({mins}m {secs}s remaining)", cooldown_remaining=cooldown_total)
            time.sleep(5)
            cooldown_total -= 5

if __name__ == "__main__":
    daemon_loop()
