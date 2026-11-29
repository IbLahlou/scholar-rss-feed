# Google Scholar RSS Feed Generator

Generate RSS feeds from Google Scholar author profiles and search queries. Works on **Windows**, macOS, and Linux.

## Features

- 📚 **Author Feeds**: Get RSS feeds of publications from any Google Scholar author profile
- 🔍 **Search Feeds**: Create RSS feeds from Google Scholar search results
- 🖥️ **Web Interface**: Easy-to-use web UI for generating feeds
- 💻 **CLI Support**: Command-line interface for scripting and automation
- 🪟 **Windows Executable**: Pre-built `.exe` for Windows users (no Python required)

## Quick Start

### Option 1: Windows Executable (Easiest)

1. Download `scholar-rss.exe` from the [Releases](https://github.com/ilahlou/scholar-rss-feed/releases) page
2. Double-click to run, or use from command line:
   ```cmd
   scholar-rss.exe serve --port 8080
   ```
3. Open http://localhost:8080 in your browser

### Option 2: Using pip

```bash
pip install -r requirements.txt
python scholar_rss.py serve
```

### Option 3: Using uv (recommended for Python users)

```bash
uv run scholar_rss.py serve
```

## Usage

### Web Server Mode

Start the server and access feeds via browser:

```bash
python scholar_rss.py serve --port 8080
```

Then open http://localhost:8080 and use the web interface.

**Feed URLs:**
- Author feed: `http://localhost:8080/author?id=AUTHOR_ID`
- Search feed: `http://localhost:8080/search?q=YOUR_QUERY`

### Command Line Mode

Generate RSS files directly:

```bash
# Get publications from an author
python scholar_rss.py author qc6CJjYAAAAJ -o hinton.xml

# Search Google Scholar
python scholar_rss.py search "machine learning" -o ml_papers.xml
```

## Finding Author IDs

1. Go to a Google Scholar profile page
2. Look at the URL: `https://scholar.google.com/citations?user=qc6CJjYAAAAJ`
3. The author ID is the value after `user=` (e.g., `qc6CJjYAAAAJ`)

## Examples

| Author | Profile | Feed URL |
|--------|---------|----------|
| Geoffrey Hinton | [Profile](https://scholar.google.com/citations?user=qc6CJjYAAAAJ) | `/author?id=qc6CJjYAAAAJ` |
| Yann LeCun | [Profile](https://scholar.google.com/citations?user=WLN3QrAAAAAJ) | `/author?id=WLN3QrAAAAAJ` |
| Yoshua Bengio | [Profile](https://scholar.google.com/citations?user=kukA0LcAAAAJ) | `/author?id=kukA0LcAAAAJ` |

## Building Windows Executable

To create a standalone Windows executable:

```bash
pip install pyinstaller
pyinstaller --onefile --name scholar-rss scholar_rss.py
```

The executable will be in the `dist/` folder.

## Adding to RSS Readers

You can add the feed URLs to any RSS reader:

- **Feedly**: Add feed → paste URL
- **Inoreader**: Subscribe → paste URL
- **NewsBlur**: Add site → paste URL
- **Thunderbird**: File → Subscribe → paste URL

## Rate Limiting

Google Scholar may temporarily block requests if you make too many. The server includes caching to minimize requests. If you get blocked, wait a few minutes before trying again.

## License

MIT License - see [LICENSE](LICENSE) file.

## Related Projects

- [scholar-feed](https://github.com/emcuttsy/scholar-feed) - RSS from Google Scholar alerts
- [Scholar-to-RSS](https://github.com/osnsyc/Scholar-to-RSS) - Uses Outlook email for alerts
- [google-scholar-rss-feed](https://github.com/Julien-cpsn/google-scholar-rss-feed) - Rust implementation
