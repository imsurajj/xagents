import os
import sys
import json
import subprocess
from flask import Flask, render_template, request, jsonify
from core.database import init_db, get_all_logs

app = Flask(__name__)
init_db()

BASE_DIR = os.path.dirname(__file__)
STATUS_FILE = os.path.join(BASE_DIR, "live_status.json")

def is_daemon_running():
    try:
        out = subprocess.check_output(
            ["powershell", "-Command", "Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like '*x_agent*' } | Measure-Object | Select-Object -ExpandProperty Count"],
            text=True
        ).strip()
        return int(out) > 0
    except Exception:
        return True

def get_live_status():
    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "phase": "active" if is_daemon_running() else "idle",
        "detail": "Engine running continuously in background.",
        "cooldown_remaining": 0
    }

@app.route("/")
def index():
    logs = get_all_logs(200)
    total_posts = sum(1 for l in logs if l["action_type"] == "post")
    total_replies = sum(1 for l in logs if l["action_type"] == "reply")
    total_quotes = sum(1 for l in logs if l["action_type"] == "quote")
    total_retweets = sum(1 for l in logs if l["action_type"] == "retweet")
    total_likes = sum(1 for l in logs if l["action_type"] == "like")

    return render_template(
        "index.html",
        logs=logs,
        total_posts=total_posts,
        total_replies=total_replies,
        total_quotes=total_quotes,
        total_retweets=total_retweets,
        total_likes=total_likes,
        is_running=is_daemon_running(),
        status_info=get_live_status()
    )

@app.route("/api/live")
def api_live():
    return jsonify({
        "is_running": is_daemon_running(),
        "status": get_live_status()
    })

@app.route("/api/toggle-daemon", methods=["POST"])
def toggle_daemon():
    if is_daemon_running():
        subprocess.run(["powershell", "-Command", "Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like '*x_daemon*' } | Stop-Process -Force"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return jsonify({"status": "stopped"})
    else:
        script = os.path.join(BASE_DIR, "core", "x_daemon.py")
        subprocess.Popen([sys.executable, script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return jsonify({"status": "running"})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
