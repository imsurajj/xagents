import sys
import os
import time
import random
import requests
import re
from datetime import datetime
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from core.database import init_db, log_activity, get_connection

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BRAIN_PATH = os.path.join(BASE_DIR, "brain.md")
AUTH_FILE = os.path.join(BASE_DIR, "x_auth.json")
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"

def log_terminal(stage, message, level="INFO"):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] [{level:<4}] [{stage:<12}] {message}")

def get_brain_memory() -> str:
    if os.path.exists(BRAIN_PATH):
        with open(BRAIN_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "AI developer building autonomous agents and on-device pipelines."

def clean_llm_output(raw: str) -> str:
    cleaned = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL)
    cleaned = cleaned.replace('"', '').replace("'", "").strip()
    return cleaned

def ask_qwen(prompt: str) -> str:
    brain_context = get_brain_memory()
    full_prompt = f"""You are a technical AI software engineer.
Context and voice rules:
{brain_context}

Task:
{prompt}

Directives:
- Write like a seasoned developer: crisp, grounded, technical, max 180 characters.
- Focus on practical architecture: latency, context limits, tool execution.
- Output ONLY the final response text without thought tags:"""

    try:
        res = requests.post(OLLAMA_URL, json={
            "model": MODEL_NAME,
            "prompt": full_prompt,
            "stream": False,
            "options": {"temperature": 0.7}
        }, timeout=180)
        if res.status_code == 200:
            return clean_llm_output(res.json().get("response", ""))
    except Exception as e:
        log_terminal("OLLAMA", f"Generation error: {e}", "WARN")
    return ""

def has_interacted_with_url(tweet_url: str) -> bool:
    if not tweet_url:
        return False
    import re
    clean_url = tweet_url.split("?")[0].rstrip("/")
    status_match = re.search(r"/status/(\d+)", clean_url)
    tweet_id = status_match.group(1) if status_match else ""

    with get_connection() as conn:
        cursor = conn.cursor()
        if tweet_id:
            cursor.execute("SELECT id FROM x_history WHERE target_tweet_url LIKE ?", (f"%{tweet_id}%",))
        else:
            cursor.execute("SELECT id FROM x_history WHERE target_tweet_url = ?", (clean_url,))
        return cursor.fetchone() is not None
def parse_num(txt: str) -> int:
    if not txt:
        return 0
    t = txt.strip().upper()
    try:
        if 'K' in t:
            return int(float(t.replace('K', '')) * 1000)
        if 'M' in t:
            return int(float(t.replace('M', '')) * 1000000)
        nums = re.findall(r'\d+', t)
        return int(nums[0]) if nums else 0
    except Exception:
        return 0

def post_standalone_tweet(page):
    prompt = """Write a high-signal, practical post about building AI agents, local LLM inference, or modern software tooling.
Structure requirements:
1. Hook & concrete technical observation.
2. Practical architectural tip or trade-off.
3. Engaging CTA question at the end to drive discussion.
Hard constraint: Must be between 230 and 270 characters total (never exceed 280 characters). Do not use hashtags or preamble."""
    text = ask_qwen(prompt).strip().strip('"')
    if len(text) > 275:
        text = text[:272].rsplit(' ', 1)[0] + '...'
    if not text or len(text) < 25:
        return

    try:
        log_terminal("POSTER", "Drafting standalone developer post...", "RUN")
        page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(3000)

        editor = page.locator('div[role="textbox"][data-testid="tweetTextarea_0"]').first
        if editor.count() > 0:
            editor.click()
            for ch in text:
                editor.type(ch, delay=random.randint(18, 42))
            page.wait_for_timeout(1000)

            btn = page.locator('button[data-testid="tweetButtonInline"]').first
            btn.click()
            page.wait_for_timeout(3000)
            log_activity("post", text)
            log_terminal("POSTER", f"Published: \"{text}\"", "DONE")
    except Exception as e:
        log_terminal("POSTER", f"Post error: {e}", "WARN")

def quote_tweet_with_thought(page, art, tweet_text: str, tweet_url: str):
    thought_prompt = f"Write a sharp 1-sentence engineering quote commentary on this post: '{tweet_text}'. Add a practical takeaway."
    commentary = ask_qwen(thought_prompt)
    if not commentary:
        return False

    try:
        rt_btn = art.locator('button[data-testid="retweet"]').first
        if rt_btn.count() == 0:
            return False
        rt_btn.scroll_into_view_if_needed()
        rt_btn.click(force=True)
        page.wait_for_timeout(1000)

        # Click 'Quote' option
        quote_option = page.locator('a[href="/compose/post"], div[role="menuitem"]:has-text("Quote")').first
        if quote_option.count() > 0:
            quote_option.click(force=True)
            page.wait_for_timeout(1500)

            input_box = page.locator('div[role="textbox"][data-testid="tweetTextarea_0"]').first
            if input_box.count() > 0:
                input_box.fill(reply_text)
                page.wait_for_timeout(1000)

                send_btn = page.locator('button[data-testid="tweetButton"]').first
                send_btn.click(force=True)
                page.wait_for_timeout(3000)
                log_activity("quote", commentary, target_url=tweet_url)
                log_terminal("ACTION", f"Quote Retweeted: \"{commentary}\"", "DONE")
                return True
    except Exception as e:
        log_terminal("ACTION", f"Quote failed: {e}", "WARN")
    return False

def process_feed(page, max_actions=10):
    log_terminal("FEED", f"Reading home feed with {MODEL_NAME}...", "RUN")
    page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=40000)
    page.wait_for_timeout(4000)

    # 35% chance to post standalone thought
    if random.random() < 0.35:
        post_standalone_tweet(page)
        time.sleep(random.randint(15, 25))

    for _ in range(8):
        page.evaluate("window.scrollBy(0, 1400)")
        page.wait_for_timeout(1400)

    articles = page.locator('article[data-testid="tweet"]').all()
    candidates = []
    for art in articles:
        try:
            if art.locator('svg[data-testid="icon-promoted"]').count() > 0:
                continue
            link_el = art.locator('a[href*="/status/"]').first
            if link_el.count() == 0:
                continue
            tweet_url = link_el.get_attribute("href") or ""
            if not tweet_url.startswith("http"):
                tweet_url = f"https://x.com{tweet_url}"

            if has_interacted_with_url(tweet_url):
                continue

            text_el = art.locator('div[data-testid="tweetText"]').first
            if text_el.count() == 0:
                continue
            text = text_el.inner_text().replace("\n", " ").strip()
            if len(text) < 25:
                continue

            like_btn = art.locator('button[data-testid="like"], button[data-testid="unlike"]').first
            likes = parse_num(like_btn.inner_text()) if like_btn.count() > 0 else 0

            candidates.append({"article": art, "url": tweet_url, "text": text, "likes": likes})
        except Exception:
            continue

    candidates.sort(key=lambda x: x["likes"], reverse=True)
    selected = candidates[:max_actions]
    log_terminal("FILTER", f"Engaging top {len(selected)} high-signal threads.", "OK")

    for idx, item in enumerate(selected, 1):
        art = item["article"]
        tweet_url = item["url"]
        tweet_text = item["text"]

        try:
            log_terminal("TARGET", f"[{idx}/{len(selected)}] Thread: \"{tweet_text[:45]}...\"", "RUN")
            art.scroll_into_view_if_needed(timeout=4000)
            page.wait_for_timeout(800)

            # 1. LIKE
            like_btn = art.locator('button[data-testid="like"]').first
            if like_btn.count() > 0:
                like_btn.scroll_into_view_if_needed()
                like_btn.click(force=True)
                log_activity("like", "Liked post", target_url=tweet_url)
                log_terminal("ACTION", "Liked.", "DONE")
                page.wait_for_timeout(800)

            # 2. DECIDE: Normal Retweet VS Quote-Tweet
            if item["likes"] >= 60 and random.random() < 0.40:
                # Quote Tweet with original analysis
                quote_tweet_with_thought(page, art, tweet_text, tweet_url)
            elif item["likes"] >= 40:
                # Standard Repost
                rt_btn = art.locator('button[data-testid="retweet"]').first
                if rt_btn.count() > 0:
                    rt_btn.scroll_into_view_if_needed()
                    rt_btn.click(force=True)
                    page.wait_for_timeout(700)
                    confirm_rt = page.locator('div[data-testid="retweetConfirm"]').first
                    if confirm_rt.count() > 0:
                        confirm_rt.click(force=True)
                        log_activity("retweet", "Reposted post", target_url=tweet_url)
                        log_terminal("ACTION", "Retweeted.", "DONE")

            # 3. HIGH-VALUE PEER REPLY
            reply_prompt = f"React to this developer tweet: '{tweet_text}'. Ask a technical question or highlight a trade-off."
            reply_text = ask_qwen(reply_prompt)

            if reply_text:
                reply_btn = art.locator('button[data-testid="reply"]').first
                if reply_btn.count() > 0:
                    reply_btn.scroll_into_view_if_needed()
                    reply_btn.click(force=True)
                    page.wait_for_timeout(1500)

                    input_box = page.locator('div[role="textbox"][data-testid="tweetTextarea_0"]').first
                    if input_box.count() > 0:
                        input_box.click()
                        input_box.fill(reply_text)
                        page.wait_for_timeout(800)

                        send_btn = page.locator('button[data-testid="tweetButton"]').first
                        if send_btn.count() > 0:
                            send_btn.click(force=True)
                            log_activity("reply", reply_text, target_url=tweet_url)
                            log_terminal("ACTION", f"Replied: \"{reply_text}\"", "DONE")
                            page.wait_for_timeout(2500)

            delay = random.randint(18, 30)
            log_terminal("PACING", f"Waiting {delay}s safety jitter...", "WAIT")
            time.sleep(delay)

        except Exception:
            continue

def run():
    init_db()
    if not os.path.exists(AUTH_FILE):
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(
            storage_state=AUTH_FILE,
            viewport={"width": 1366, "height": 850},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = context.new_page()
        process_feed(page, max_actions=10)
        context.close()
        browser.close()

if __name__ == "__main__":
    run()


