import sys
import os
import time
import re
import json
import requests
from datetime import datetime
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BRAIN_PATH = os.path.join(BASE_DIR, "brain.md")
TARGETS_PATH = os.path.join(BASE_DIR, "targets.md")
AUTH_FILE = os.path.join(BASE_DIR, "x_auth.json")
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"

DOMAIN = "x" + "." + "com"
BASE_URL = "https://" + DOMAIN

# ANSI Colors
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
MAGENTA = "\033[35m"
BLUE = "\033[34m"
RED = "\033[31m"
WHITE = "\033[37m"

def ui_badge(badge_text: str, color: str = CYAN) -> str:
    ts = datetime.now().strftime("%H:%M:%S")
    return f"{DIM}[{ts}]{RESET} {color}{BOLD}[{badge_text:<9}]{RESET}"

def clean_llm_output(raw: str) -> str:
    cleaned = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL)
    cleaned = re.sub(r'```(?:markdown)?', '', cleaned)
    return cleaned.strip()

def load_targets(file_path: str) -> list:
    if not os.path.exists(file_path):
        return []
    handles = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line_str = line.strip()
            if line_str.startswith("#"):
                continue
            match = re.search(r"[-*]?\s*@?([A-Za-z0-9_]{1,15})\b", line_str)
            if match:
                h = match.group(1).strip()
                if h and h.lower() not in ["target", "targets", "account", "accounts"]:
                    handles.append(h)
    return list(dict.fromkeys(handles))

def prompt_qwen_lightweight(prompt: str) -> str:
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": True,
        "keep_alive": "30m",
        "options": {
            "temperature": 0.3,
            "num_predict": 120,
            "num_ctx": 1536
        }
    }
    accumulated = ""
    start_t = time.time()
    try:
        with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=60) as res:
            if res.status_code == 200:
                for line in res.iter_lines():
                    if line:
                        chunk = json.loads(line.decode('utf-8'))
                        accumulated += chunk.get("response", "")
                        if chunk.get("done", False):
                            break
                dur = round(time.time() - start_t, 1)
                print(f" {DIM}(done in {dur}s){RESET}")
                return clean_llm_output(accumulated)
    except Exception as e:
        print(f"\n{ui_badge('ERROR', RED)} LLM failure: {e}")
    return ""

def harvest_user_posts(page, handle, max_posts=12):
    profile_dest = f"{BASE_URL}/{handle}"
    page.goto(profile_dest, wait_until="domcontentloaded", timeout=40000)
    try:
        page.wait_for_selector('article[data-testid="tweet"]', timeout=10000)
    except Exception:
        pass

    collected_texts = []
    scrolls = 0
    while len(collected_texts) < max_posts and scrolls < 3:
        articles = page.locator('article[data-testid="tweet"]').all()
        for art in articles:
            if len(collected_texts) >= max_posts:
                break
            try:
                if art.locator('div[data-testid="socialContext"]').count() > 0:
                    continue
                text_el = art.locator('div[data-testid="tweetText"]').first
                if text_el.count() == 0:
                    continue
                t = text_el.inner_text().replace("\n", " ").strip()
                if len(t) > 25 and t not in collected_texts:
                    collected_texts.append(t)
            except Exception:
                continue
        page.evaluate("window.scrollBy(0, 1000)")
        page.wait_for_timeout(800)
        scrolls += 1

    return collected_texts

def run_training_from_targets():
    os.system("")
    print(f"\n{BOLD}{CYAN}========================================================================{RESET}")
    print(f"{BOLD}{WHITE}     X AGENT - FAST CREATOR INTELLIGENCE TRAINER{RESET}")
    print(f"{DIM} Model: {MODEL_NAME} (Fast ~1.9GB) | Source: targets.md | Target: brain.md{RESET}")
    print(f"{BOLD}{CYAN}========================================================================{RESET}\n")

    if not os.path.exists(AUTH_FILE):
        print(f"{ui_badge('FATAL', RED)} Missing {AUTH_FILE}. Please sync auth session first.")
        sys.exit(1)

    handles = load_targets(TARGETS_PATH)
    if not handles:
        print(f"{ui_badge('WARN', YELLOW)} No targets found in {TARGETS_PATH}. Add handles and rerun.")
        sys.exit(0)

    print(f"{ui_badge('FOUND', GREEN)} Queued {BOLD}{len(handles)}{RESET} creators from targets.md:\n")
    for h in handles:
        print(f"       {DIM}├── @{h}{RESET}")
    print("")

    if not os.path.exists(BRAIN_PATH) or os.path.getsize(BRAIN_PATH) < 50:
        with open(BRAIN_PATH, "w", encoding="utf-8") as f:
            f.write("# Autonomous AI Developer Brain & Memory Bank\n\n")

    start_total_time = time.time()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-blink-features=AutomationControlled"]
        )
        context = browser.new_context(
            storage_state=AUTH_FILE,
            viewport={"width": 1440, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        total = len(handles)
        for idx, handle in enumerate(handles, 1):
            progress_str = f"[{idx:02d}/{total:02d}]"
            print(f"{BOLD}{MAGENTA}{progress_str}{RESET} {BOLD}Target Creator: @{handle}{RESET}")

            try:
                posts = harvest_user_posts(page, handle, max_posts=12)
                if not posts:
                    print(f"       {DIM}└── No tweets harvested from profile, skipping...{RESET}\n")
                    continue

                print(f"       {DIM}├── Harvested:{RESET} {BOLD}{len(posts)}{RESET} recent posts")

                sample_str = "\n".join([f"- {p[:90]}" for p in posts[:4]])
                prompt = f"""Posts from @{handle}:
{sample_str}

Summarize in exactly 2 concise bullet points:
1. Technical specialty (e.g. system architecture, AI research, bootstrap engineering).
2. Posting style (e.g. short one-liners, benchmark stats, questions).
Output ONLY the 2 bullets:"""

                sys.stdout.write(f"       {DIM}├── Synthesizing with {MODEL_NAME}...{RESET}")
                sys.stdout.flush()

                analysis = prompt_qwen_lightweight(prompt)

                if analysis:
                    entry = f"\n### Creator Pattern: @{handle}\n{analysis}\n"
                    with open(BRAIN_PATH, "a", encoding="utf-8") as f:
                        f.write(entry)
                    print(f"       {GREEN}├── Memory Saved:{RESET} Appended to brain.md")

                for remaining in range(3, 0, -1):
                    sys.stdout.write(f"\r       {YELLOW}└── Hardware cooldown:{RESET} {remaining}s remaining... ")
                    sys.stdout.flush()
                    time.sleep(1)
                sys.stdout.write(f"\r       {GREEN}└── Hardware cooldown:{RESET} ready.                  \n\n")

            except Exception as loop_err:
                print(f"       {RED}└── Skipped @{handle}:{RESET} {loop_err}\n")
                continue

        context.close()
        browser.close()

    total_mins = round((time.time() - start_total_time) / 60, 1)
    print(f"{BOLD}{CYAN}========================================================================{RESET}")
    print(f"{ui_badge('SUCCESS', GREEN)} Successfully analyzed {total} creators in {total_mins} mins!")
    print(f"{DIM}Output written to: {BRAIN_PATH}{RESET}")
    print(f"{BOLD}{CYAN}========================================================================{RESET}\n")
    sys.exit(0)

if __name__ == "__main__":
    try:
        run_training_from_targets()
    except KeyboardInterrupt:
        print("\n\n[!] Stopped by operator. Existing progress saved in brain.md.")
        sys.exit(0)
