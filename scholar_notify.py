#!/usr/bin/env python3
"""
Google Scholar Notification Monitor

Monitors Google Scholar for new papers and sends desktop notifications.
Works on Linux (GNOME/KDE) and Windows.
"""

import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("Missing dependencies. Install with:")
    print("  pip install requests beautifulsoup4")
    sys.exit(1)

# Data storage
DATA_DIR = Path.home() / ".scholar_notify"
SEEN_FILE = DATA_DIR / "seen_papers.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}


def send_notification(title: str, message: str, url: str = ""):
    """Send desktop notification based on OS."""
    system = platform.system()

    if system == "Linux":
        try:
            cmd = ["notify-send", "-i", "accessories-dictionary", "-u", "normal", title, message]
            subprocess.run(cmd, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

    elif system == "Windows":
        try:
            # Try plyer first
            from plyer import notification
            notification.notify(title=title, message=message, timeout=10)
            return True
        except ImportError:
            pass

        try:
            # Fallback: Windows toast via PowerShell
            ps = f'''
            Add-Type -AssemblyName System.Windows.Forms
            $balloon = New-Object System.Windows.Forms.NotifyIcon
            $balloon.Icon = [System.Drawing.SystemIcons]::Information
            $balloon.BalloonTipTitle = "{title}"
            $balloon.BalloonTipText = "{message}"
            $balloon.Visible = $true
            $balloon.ShowBalloonTip(10000)
            '''
            subprocess.run(["powershell", "-Command", ps], capture_output=True)
            return True
        except Exception:
            pass

    elif system == "Darwin":
        try:
            subprocess.run([
                "osascript", "-e",
                f'display notification "{message}" with title "{title}"'
            ], check=True)
            return True
        except Exception:
            pass

    # Fallback: console
    print(f"\n🔔 {title}")
    print(f"   {message}")
    if url:
        print(f"   {url}")
    return False


def load_seen_papers() -> set:
    """Load previously seen paper IDs."""
    if SEEN_FILE.exists():
        try:
            data = json.loads(SEEN_FILE.read_text())
            return set(data.get("seen", []))
        except Exception:
            pass
    return set()


def save_seen_papers(seen: set):
    """Save seen paper IDs."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SEEN_FILE.write_text(json.dumps({"seen": list(seen)[-1000:]}))  # Keep last 1000


def get_paper_id(title: str) -> str:
    """Generate unique ID for a paper."""
    return hashlib.md5(title.lower().strip().encode()).hexdigest()[:16]


def fetch_scholar_search(query: str, session: requests.Session) -> list:
    """Fetch papers from Google Scholar search."""
    url = f"https://scholar.google.com/scholar?q={requests.utils.quote(query)}&hl=en&as_sdt=0,5&as_ylo={datetime.now().year}"

    try:
        resp = session.get(url, headers=HEADERS, timeout=30)
        if resp.status_code == 429 or "captcha" in resp.text.lower():
            print(f"  ⚠ Rate limited for query: {query}")
            return []
        resp.raise_for_status()
    except Exception as e:
        print(f"  ⚠ Fetch error: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    papers = []

    for item in soup.select("div.gs_ri"):
        title_elem = item.select_one("h3.gs_rt a")
        if not title_elem:
            title_elem = item.select_one("h3.gs_rt")

        title = title_elem.get_text(strip=True) if title_elem else ""
        if not title:
            continue

        link = ""
        if title_elem and title_elem.name == "a":
            link = title_elem.get("href", "")

        authors_elem = item.select_one("div.gs_a")
        authors = authors_elem.get_text(strip=True) if authors_elem else ""

        snippet_elem = item.select_one("div.gs_rs")
        snippet = snippet_elem.get_text(strip=True)[:150] if snippet_elem else ""

        year_match = re.search(r"\b(202[4-9]|203\d)\b", authors)
        year = year_match.group(0) if year_match else ""

        papers.append({
            "id": get_paper_id(title),
            "title": title,
            "authors": authors,
            "year": year,
            "snippet": snippet,
            "url": link,
        })

    return papers


def fetch_author_papers(author_id: str, session: requests.Session) -> list:
    """Fetch papers from author profile."""
    url = f"https://scholar.google.com/citations?user={author_id}&hl=en&sortby=pubdate"

    try:
        resp = session.get(url, headers=HEADERS, timeout=30)
        if resp.status_code == 429 or "captcha" in resp.text.lower():
            print(f"  ⚠ Rate limited for author: {author_id}")
            return []
        resp.raise_for_status()
    except Exception as e:
        print(f"  ⚠ Fetch error: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    papers = []

    author_name_elem = soup.select_one("#gsc_prf_in")
    author_name = author_name_elem.get_text(strip=True) if author_name_elem else author_id

    for row in soup.select("tr.gsc_a_tr"):
        title_elem = row.select_one("a.gsc_a_at")
        if not title_elem:
            continue

        title = title_elem.get_text(strip=True)
        link = title_elem.get("href", "")
        if link and not link.startswith("http"):
            link = f"https://scholar.google.com{link}"

        year_elem = row.select_one("span.gsc_a_h")
        year = year_elem.get_text(strip=True) if year_elem else ""

        papers.append({
            "id": get_paper_id(title),
            "title": title,
            "authors": author_name,
            "year": year,
            "url": link,
        })

    return papers


def check_for_new(queries: list, authors: list, seen: set, session: requests.Session) -> list:
    """Check for new papers."""
    new_papers = []

    for query in queries:
        papers = fetch_scholar_search(query, session)
        for p in papers:
            if p["id"] not in seen:
                p["source"] = f"Search: {query}"
                new_papers.append(p)

    for author_id in authors:
        papers = fetch_author_papers(author_id, session)
        for p in papers:
            if p["id"] not in seen:
                p["source"] = f"Author: {p['authors']}"
                new_papers.append(p)

    return new_papers


def monitor_loop(queries: list, authors: list, interval: int):
    """Main monitoring loop."""
    seen = load_seen_papers()
    session = requests.Session()

    print(f"📚 Scholar Monitor started at {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"   Watching queries: {queries}")
    print(f"   Watching authors: {authors}")
    print(f"   Interval: {interval} minutes")
    print(f"   Press Ctrl+C to stop\n")

    first_run = True

    while True:
        try:
            timestamp = datetime.now().strftime('%H:%M')
            new_papers = check_for_new(queries, authors, seen, session)

            for p in new_papers:
                seen.add(p["id"])

                if not first_run:
                    send_notification(
                        f"📄 {p['source']}",
                        p["title"][:100],
                        p.get("url", "")
                    )

                print(f"[{timestamp}] NEW: {p['title'][:70]}...")
                if p.get("url"):
                    print(f"         {p['url']}")

            save_seen_papers(seen)

            if first_run:
                print(f"[{timestamp}] Initial scan complete: {len(new_papers)} papers cached")
                first_run = False
            elif not new_papers:
                print(f"[{timestamp}] No new papers")

            # Sleep with countdown
            for remaining in range(interval * 60, 0, -60):
                time.sleep(60)

        except KeyboardInterrupt:
            print("\n👋 Stopping monitor...")
            save_seen_papers(seen)
            break
        except Exception as e:
            print(f"[Error] {e}")
            time.sleep(60)


def check_once(queries: list, authors: list):
    """Single check."""
    seen = load_seen_papers()
    session = requests.Session()

    print(f"🔍 Checking for new papers...\n")

    new_papers = check_for_new(queries, authors, seen, session)

    if new_papers:
        print(f"Found {len(new_papers)} new papers:\n")
        for p in new_papers:
            print(f"📄 {p['title']}")
            print(f"   {p['authors']} ({p.get('year', 'N/A')})")
            if p.get("url"):
                print(f"   {p['url']}")
            print()

            send_notification("📄 New paper", p["title"][:100], p.get("url", ""))
            seen.add(p["id"])

        save_seen_papers(seen)
    else:
        print("No new papers found")


def main():
    parser = argparse.ArgumentParser(
        description="Monitor Google Scholar for new papers with desktop notifications",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Monitor ML papers every 30 minutes
  python scholar_notify.py monitor -q "machine learning" -i 30

  # Monitor multiple topics
  python scholar_notify.py monitor -q "deep learning" -q "LLM"

  # Monitor author (find ID in their Scholar profile URL)
  python scholar_notify.py monitor -a qc6CJjYAAAAJ -i 60

  # One-time check
  python scholar_notify.py check -q "transformers"

  # Test notifications
  python scholar_notify.py test

  # Clear cache (re-notify all papers)
  python scholar_notify.py clear
        """
    )

    subparsers = parser.add_subparsers(dest="command")

    mon = subparsers.add_parser("monitor", help="Start monitoring loop")
    mon.add_argument("-q", "--query", action="append", default=[], help="Search query")
    mon.add_argument("-a", "--author", action="append", default=[], help="Author ID")
    mon.add_argument("-i", "--interval", type=int, default=60, help="Minutes between checks (default: 60)")

    chk = subparsers.add_parser("check", help="One-time check")
    chk.add_argument("-q", "--query", action="append", default=[], help="Search query")
    chk.add_argument("-a", "--author", action="append", default=[], help="Author ID")

    subparsers.add_parser("test", help="Test notification")
    subparsers.add_parser("clear", help="Clear seen papers cache")

    args = parser.parse_args()

    if args.command == "monitor":
        if not args.query and not args.author:
            parser.error("Need at least one -q or -a")
        monitor_loop(args.query, args.author, args.interval)

    elif args.command == "check":
        if not args.query and not args.author:
            parser.error("Need at least one -q or -a")
        check_once(args.query, args.author)

    elif args.command == "test":
        print("Testing notification...")
        ok = send_notification("🧪 Scholar Monitor", "Notifications are working!", "")
        print("✓ Done" if ok else "✓ Printed to console")

    elif args.command == "clear":
        if SEEN_FILE.exists():
            SEEN_FILE.unlink()
            print("✓ Cache cleared")
        else:
            print("No cache")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
