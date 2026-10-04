from playwright.sync_api import sync_playwright

def connect_brave():
    print("[*] Connecting to live Brave instance on port 9222...")
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
            
            print(f"[SUCCESS] Attached to Brave! Current active URL: {page.url}")
            
            # Save storage state for future silent background runs
            context.storage_state(path="C:/x_agent/x_auth.json")
            print("[SUCCESS] Session tokens & cookies exported to C:/x_agent/x_auth.json!")
            
        except Exception as e:
            print(f"[ERROR] Could not connect: {e}")
            print("Ensure Brave was launched with the --remote-debugging-port=9222 flag.")

if __name__ == "__main__":
    connect_brave()
