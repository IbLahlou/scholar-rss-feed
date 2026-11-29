#!/usr/bin/env python3
"""
Paper Notification Monitor

Monitors Semantic Scholar + arXiv for new papers and sends desktop notifications.

STATUS: PLACEHOLDER - needs API key or different IP to work.
- Semantic Scholar: requires API key for reliable access (free at semanticscholar.org/product/api)
- arXiv: works but doesn't have real-time search, only category feeds

TODO: Get Semantic Scholar API key and add to config
"""

import argparse
import json
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    print("pip install requests")
    sys.exit(1)

DATA_DIR = Path.home() / ".paper_notify"
SEEN_FILE = DATA_DIR / "seen.json"
API_URL = "https://api.semanticscholar.org/graph/v1/paper/search"


def notify(title: str, message: str):
    """Send desktop notification."""
    system = platform.system()

    if system == "Linux":
        try:
            subprocess.run(["notify-send", "-u", "normal", "-i", "accessories-dictionary", title, message], check=True)
            return
        except Exception:
            pass

    elif system == "Windows":
        try:
            ps = f'''
            Add-Type -AssemblyName System.Windows.Forms
            $n = New-Object System.Windows.Forms.NotifyIcon
            $n.Icon = [System.Drawing.SystemIcons]::Information
            $n.BalloonTipTitle = "{title}"
            $n.BalloonTipText = "{message}"
            $n.Visible = $true
            $n.ShowBalloonTip(10000)
            Start-Sleep -Seconds 1
            $n.Dispose()
            '''
            subprocess.run(["powershell", "-Command", ps], capture_output=True)
            return
        except Exception:
            pass

    elif system == "Darwin":
        try:
            subprocess.run(["osascript", "-e", f'display notification "{message}" with title "{title}"'], check=True)
            return
        except Exception:
            pass

    print(f"🔔 {title}: {message}")


def load_seen() -> set:
    if SEEN_FILE.exists():
        return set(json.loads(SEEN_FILE.read_text()).get("ids", []))
    return set()


def save_seen(seen: set):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SEEN_FILE.write_text(json.dumps({"ids": list(seen)[-2000:]}))


def search_papers(query: str, limit: int = 20) -> list:
    """Search Semantic Scholar API."""
    params = {
        "query": query,
        "limit": limit,
        "fields": "paperId,title,authors,year,url,publicationDate",
    }
    try:
        resp = requests.get(API_URL, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data.get("data", [])
    except Exception as e:
        print(f"API error: {e}")
        return []


def check_new(queries: list, seen: set) -> list:
    """Check for new papers."""
    new = []
    for q in queries:
        papers = search_papers(q)
        for p in papers:
            pid = p.get("paperId")
            if pid and pid not in seen:
                authors = ", ".join([a.get("name", "") for a in p.get("authors", [])[:3]])
                new.append({
                    "id": pid,
                    "title": p.get("title", "Untitled"),
                    "authors": authors,
                    "year": p.get("year", ""),
                    "url": p.get("url", ""),
                    "query": q,
                })
        time.sleep(1)  # Rate limit respect
    return new


def monitor(queries: list, interval: int):
    """Monitor loop."""
    seen = load_seen()
    print(f"📚 Paper Monitor started - {datetime.now().strftime('%H:%M')}")
    print(f"   Watching: {', '.join(queries)}")
    print(f"   Interval: {interval} min")
    print(f"   Ctrl+C to stop\n")

    first = True
    while True:
        try:
            ts = datetime.now().strftime('%H:%M')
            new_papers = check_new(queries, seen)

            for p in new_papers:
                seen.add(p["id"])
                if not first:
                    notify(f"📄 New: {p['query']}", p["title"][:80])
                print(f"[{ts}] {p['title'][:60]}...")

            save_seen(seen)

            if first:
                print(f"[{ts}] Cached {len(new_papers)} papers")
                first = False
            elif not new_papers:
                print(f"[{ts}] No new papers")

            time.sleep(interval * 60)

        except KeyboardInterrupt:
            print("\n👋 Stopped")
            break


def check_once(queries: list):
    """Single check."""
    seen = load_seen()
    new_papers = check_new(queries, seen)

    if new_papers:
        print(f"\n📚 {len(new_papers)} new papers:\n")
        for p in new_papers:
            print(f"• {p['title']}")
            print(f"  {p['authors']} ({p['year']})")
            if p['url']:
                print(f"  {p['url']}")
            print()
            notify("📄 New paper", p["title"][:80])
            seen.add(p["id"])
        save_seen(seen)
    else:
        print("No new papers")


def main():
    parser = argparse.ArgumentParser(description="Paper notification monitor (Semantic Scholar)")
    sub = parser.add_subparsers(dest="cmd")

    m = sub.add_parser("monitor", help="Start monitoring")
    m.add_argument("-q", "--query", action="append", required=True, help="Search query")
    m.add_argument("-i", "--interval", type=int, default=30, help="Minutes (default: 30)")

    c = sub.add_parser("check", help="One-time check")
    c.add_argument("-q", "--query", action="append", required=True, help="Search query")

    sub.add_parser("test", help="Test notification")
    sub.add_parser("clear", help="Clear cache")

    args = parser.parse_args()

    if args.cmd == "monitor":
        monitor(args.query, args.interval)
    elif args.cmd == "check":
        check_once(args.query)
    elif args.cmd == "test":
        notify("🧪 Test", "Notifications work!")
        print("✓ Sent")
    elif args.cmd == "clear":
        SEEN_FILE.unlink(missing_ok=True)
        print("✓ Cleared")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
