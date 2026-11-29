#!/usr/bin/env python3
"""
Google Scholar RSS Feed Generator

Generates RSS feeds from Google Scholar author profiles or search queries.
Works on Windows, macOS, and Linux.
"""

import argparse
import hashlib
import re
import sys
import urllib.parse
from datetime import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("Missing dependencies. Install with:")
    print("  pip install requests beautifulsoup4")
    print("Or:")
    print("  uv pip install requests beautifulsoup4")
    sys.exit(1)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def get_scholar_author_publications(author_id: str) -> list[dict]:
    """Fetch publications from a Google Scholar author profile."""
    url = f"https://scholar.google.com/citations?user={author_id}&hl=en&sortby=pubdate"

    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching author profile: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    publications = []

    for row in soup.select("tr.gsc_a_tr"):
        title_elem = row.select_one("a.gsc_a_at")
        if not title_elem:
            continue

        title = title_elem.get_text(strip=True)
        link = title_elem.get("href", "")
        if link and not link.startswith("http"):
            link = f"https://scholar.google.com{link}"

        authors_elem = row.select_one("div.gs_gray")
        authors = authors_elem.get_text(strip=True) if authors_elem else ""

        year_elem = row.select_one("span.gsc_a_h")
        year = year_elem.get_text(strip=True) if year_elem else ""

        citations_elem = row.select_one("a.gsc_a_ac")
        citations = citations_elem.get_text(strip=True) if citations_elem else "0"

        publications.append({
            "title": title,
            "link": link,
            "authors": authors,
            "year": year,
            "citations": citations,
            "guid": hashlib.md5(title.encode()).hexdigest(),
        })

    author_name_elem = soup.select_one("#gsc_prf_in")
    author_name = author_name_elem.get_text(strip=True) if author_name_elem else "Unknown Author"

    return {"author": author_name, "publications": publications}


def search_scholar(query: str, num_results: int = 20) -> list[dict]:
    """Search Google Scholar for papers matching a query."""
    encoded_query = urllib.parse.quote(query)
    url = f"https://scholar.google.com/scholar?q={encoded_query}&hl=en&num={num_results}"

    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error searching Scholar: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    results = []

    for item in soup.select("div.gs_ri"):
        title_elem = item.select_one("h3.gs_rt a")
        if not title_elem:
            title_elem = item.select_one("h3.gs_rt")

        title = title_elem.get_text(strip=True) if title_elem else "Untitled"
        link = ""
        if title_elem and title_elem.name == "a":
            link = title_elem.get("href", "")

        authors_elem = item.select_one("div.gs_a")
        authors = authors_elem.get_text(strip=True) if authors_elem else ""

        snippet_elem = item.select_one("div.gs_rs")
        snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""

        year_match = re.search(r"\b(19|20)\d{2}\b", authors)
        year = year_match.group(0) if year_match else ""

        results.append({
            "title": title,
            "link": link,
            "authors": authors,
            "year": year,
            "snippet": snippet,
            "guid": hashlib.md5(title.encode()).hexdigest(),
        })

    return {"query": query, "results": results}


def generate_rss(data: dict, feed_type: str = "author") -> str:
    """Generate RSS XML from publication data."""
    now = datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S +0000")

    if feed_type == "author":
        title = f"Google Scholar - {data['author']}"
        description = f"Publications by {data['author']}"
        items = data.get("publications", [])
    else:
        title = f"Google Scholar Search: {data['query']}"
        description = f"Search results for: {data['query']}"
        items = data.get("results", [])

    rss = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
    <title>{escape_xml(title)}</title>
    <link>https://scholar.google.com</link>
    <description>{escape_xml(description)}</description>
    <lastBuildDate>{now}</lastBuildDate>
    <generator>Scholar RSS Feed Generator</generator>
'''

    for item in items:
        pub_date = f"01 Jan {item.get('year', '2024')} 00:00:00 +0000" if item.get("year") else now

        description_parts = []
        if item.get("authors"):
            description_parts.append(f"Authors: {item['authors']}")
        if item.get("citations"):
            description_parts.append(f"Citations: {item['citations']}")
        if item.get("snippet"):
            description_parts.append(item["snippet"])
        if item.get("year"):
            description_parts.append(f"Year: {item['year']}")

        item_description = " | ".join(description_parts)

        rss += f'''    <item>
        <title>{escape_xml(item.get("title", "Untitled"))}</title>
        <link>{escape_xml(item.get("link", ""))}</link>
        <description>{escape_xml(item_description)}</description>
        <guid isPermaLink="false">{item.get("guid", "")}</guid>
        <pubDate>{pub_date}</pubDate>
    </item>
'''

    rss += '''</channel>
</rss>'''

    return rss


def escape_xml(text: str) -> str:
    """Escape special XML characters."""
    if not text:
        return ""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


class RSSHandler(SimpleHTTPRequestHandler):
    """HTTP handler for serving RSS feeds."""

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        if parsed.path == "/author":
            author_id = params.get("id", [""])[0]
            if not author_id:
                self.send_error(400, "Missing 'id' parameter")
                return

            data = get_scholar_author_publications(author_id)
            if not data:
                self.send_error(500, "Failed to fetch author data")
                return

            rss = generate_rss(data, "author")
            self.send_rss_response(rss)

        elif parsed.path == "/search":
            query = params.get("q", [""])[0]
            if not query:
                self.send_error(400, "Missing 'q' parameter")
                return

            data = search_scholar(query)
            if not data:
                self.send_error(500, "Failed to search Scholar")
                return

            rss = generate_rss(data, "search")
            self.send_rss_response(rss)

        elif parsed.path == "/" or parsed.path == "":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(self.get_index_html().encode())

        else:
            self.send_error(404, "Not Found")

    def send_rss_response(self, rss: str):
        self.send_response(200)
        self.send_header("Content-Type", "application/rss+xml; charset=utf-8")
        self.send_header("Cache-Control", "max-age=3600")
        self.end_headers()
        self.wfile.write(rss.encode("utf-8"))

    def get_index_html(self) -> str:
        return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Google Scholar RSS Feed Generator</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; line-height: 1.6; }
        h1 { color: #1a73e8; }
        code { background: #f1f3f4; padding: 2px 8px; border-radius: 4px; }
        .endpoint { background: #e8f0fe; padding: 15px; border-radius: 8px; margin: 20px 0; }
        .endpoint h3 { margin-top: 0; color: #1a73e8; }
        input[type="text"] { width: 300px; padding: 8px; border: 1px solid #ddd; border-radius: 4px; }
        button { background: #1a73e8; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; }
        button:hover { background: #1557b0; }
        a { color: #1a73e8; }
    </style>
</head>
<body>
    <h1>📚 Google Scholar RSS Feed Generator</h1>
    <p>Generate RSS feeds from Google Scholar author profiles or search queries.</p>

    <div class="endpoint">
        <h3>Author Feed</h3>
        <p>Get publications from a Google Scholar author profile.</p>
        <p><strong>URL:</strong> <code>/author?id=AUTHOR_ID</code></p>
        <p>Find your author ID in your Google Scholar profile URL:<br>
        <code>https://scholar.google.com/citations?user=<strong>AUTHOR_ID</strong></code></p>
        <form action="/author" method="get">
            <input type="text" name="id" placeholder="Enter Author ID (e.g., qc6CJjYAAAAJ)">
            <button type="submit">Generate Feed</button>
        </form>
    </div>

    <div class="endpoint">
        <h3>Search Feed</h3>
        <p>Search Google Scholar and get results as RSS.</p>
        <p><strong>URL:</strong> <code>/search?q=YOUR_QUERY</code></p>
        <form action="/search" method="get">
            <input type="text" name="q" placeholder="Enter search query">
            <button type="submit">Generate Feed</button>
        </form>
    </div>

    <h2>How to Use</h2>
    <ol>
        <li>Find a Google Scholar author profile or enter a search query</li>
        <li>Use the forms above or construct the URL manually</li>
        <li>Add the feed URL to your favorite RSS reader</li>
    </ol>

    <h2>Examples</h2>
    <ul>
        <li><a href="/author?id=qc6CJjYAAAAJ">/author?id=qc6CJjYAAAAJ</a> - Geoffrey Hinton's publications</li>
        <li><a href="/search?q=machine+learning">/search?q=machine+learning</a> - Search for machine learning papers</li>
    </ul>
</body>
</html>'''

    def log_message(self, format, *args):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {args[0]}")


def main():
    parser = argparse.ArgumentParser(
        description="Google Scholar RSS Feed Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start the web server
  python scholar_rss.py serve --port 8080

  # Generate RSS for an author (save to file)
  python scholar_rss.py author qc6CJjYAAAAJ > hinton.xml

  # Generate RSS for a search query
  python scholar_rss.py search "deep learning" > deep_learning.xml
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Serve command
    serve_parser = subparsers.add_parser("serve", help="Start RSS feed server")
    serve_parser.add_argument("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1)")
    serve_parser.add_argument("--port", type=int, default=8080, help="Port to listen on (default: 8080)")

    # Author command
    author_parser = subparsers.add_parser("author", help="Generate RSS for an author")
    author_parser.add_argument("author_id", help="Google Scholar author ID")
    author_parser.add_argument("-o", "--output", help="Output file (default: stdout)")

    # Search command
    search_parser = subparsers.add_parser("search", help="Generate RSS for a search query")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument("-n", "--num", type=int, default=20, help="Number of results")
    search_parser.add_argument("-o", "--output", help="Output file (default: stdout)")

    args = parser.parse_args()

    if args.command == "serve":
        server = HTTPServer((args.host, args.port), RSSHandler)
        print(f"🚀 Server running at http://{args.host}:{args.port}")
        print("Press Ctrl+C to stop")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")

    elif args.command == "author":
        data = get_scholar_author_publications(args.author_id)
        if not data:
            print("Failed to fetch author data", file=sys.stderr)
            sys.exit(1)

        rss = generate_rss(data, "author")
        if args.output:
            Path(args.output).write_text(rss, encoding="utf-8")
            print(f"RSS saved to {args.output}")
        else:
            print(rss)

    elif args.command == "search":
        data = search_scholar(args.query, args.num)
        if not data:
            print("Failed to search Scholar", file=sys.stderr)
            sys.exit(1)

        rss = generate_rss(data, "search")
        if args.output:
            Path(args.output).write_text(rss, encoding="utf-8")
            print(f"RSS saved to {args.output}")
        else:
            print(rss)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
