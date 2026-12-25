"""Submit changed public content after a successful Pages deployment."""
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.request import Request, urlopen

HOST = "balamenon.com"
KEY = "9a7f715f3610f116eafaa47f2ea24def"
CONTENT = {
    "index.html": "/",
    "insights.html": "/insights.html",
    "llms.txt": "/llms.txt",
    "llms-full.txt": "/llms-full.txt",
}


def notify():
    changes = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", os.environ["BEFORE"], "HEAD"],
        text=True,
    ).splitlines()
    urls = [f"https://{HOST}{path}" for file, path in CONTENT.items() if file in changes]
    if not urls:
        print("No public content changed.")
        return
    if Path(f"{KEY}.txt").read_text(encoding="utf-8").strip() != KEY:
        raise ValueError("IndexNow ownership file does not match the key")

    # Allow the new key to propagate before sending a notification.
    for attempt in range(5):
        try:
            with urlopen(f"https://{HOST}/{KEY}.txt", timeout=10) as response:
                if response.read().strip() == KEY.encode():
                    break
        except OSError:
            if attempt == 4:
                raise
        time.sleep(8)
    else:
        raise RuntimeError("The published IndexNow key does not match")

    payload = {"host": HOST, "key": KEY, "urlList": urls}
    request = Request(
        "https://api.indexnow.org/indexnow",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    with urlopen(request, timeout=30) as response:
        print(f"IndexNow HTTP {response.status} for {', '.join(urls)}")
        if response.status not in (200, 202):
            raise RuntimeError("Unexpected IndexNow response")


if __name__ == "__main__":
    notify()
