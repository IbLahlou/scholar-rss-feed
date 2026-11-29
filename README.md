# Google Scholar Notification Monitor

Get **desktop notifications** when new papers appear on Google Scholar. Works on **Windows**, **Linux (GNOME/KDE)**, and **macOS**.

## Features

- 🔔 **Desktop Notifications**: Get notified when new papers are published
- 🔍 **Search Monitoring**: Watch for papers matching keywords
- 👤 **Author Monitoring**: Track new publications from specific researchers
- 💾 **Smart Caching**: Only notifies you about papers you haven't seen
- 🪟 **Cross-platform**: Works on Windows, Linux, and macOS

## Quick Start

### Install

```bash
# Clone
git clone https://github.com/IbLahlou/scholar-rss-feed.git
cd scholar-rss-feed

# Install dependencies
pip install -r requirements.txt
# Or with uv:
uv sync
```

### Test Notifications

```bash
python scholar_notify.py test
# Or: uv run scholar_notify.py test
```

### Monitor for New Papers

```bash
# Monitor ML papers every 30 minutes
python scholar_notify.py monitor -q "machine learning" -i 30

# Monitor multiple topics
python scholar_notify.py monitor -q "deep learning" -q "LLM" -q "transformers"

# Monitor a specific author
python scholar_notify.py monitor -a qc6CJjYAAAAJ -i 60

# Combine both
python scholar_notify.py monitor -q "neural networks" -a qc6CJjYAAAAJ -i 60
```

### One-time Check

```bash
python scholar_notify.py check -q "transformers"
```

## Finding Author IDs

1. Go to a Google Scholar profile: `https://scholar.google.com/citations?user=qc6CJjYAAAAJ`
2. The author ID is after `user=` (e.g., `qc6CJjYAAAAJ`)

**Example authors:**
- Geoffrey Hinton: `qc6CJjYAAAAJ`
- Yann LeCun: `WLN3QrAAAAAJ`
- Yoshua Bengio: `kukA0LcAAAAJ`

## Commands

| Command | Description |
|---------|-------------|
| `monitor` | Start continuous monitoring with notifications |
| `check` | One-time check for new papers |
| `test` | Test if notifications work on your system |
| `clear` | Clear the seen papers cache |

## Options

| Option | Description |
|--------|-------------|
| `-q, --query` | Search query to monitor (can use multiple) |
| `-a, --author` | Author ID to monitor (can use multiple) |
| `-i, --interval` | Minutes between checks (default: 60) |

## Windows Users

### Option 1: Run directly
```cmd
python scholar_notify.py monitor -q "your topic" -i 30
```

### Option 2: Build executable
```cmd
pip install pyinstaller
pyinstaller --onefile --name scholar-notify scholar_notify.py
```
Then run `dist\scholar-notify.exe`

### Option 3: Use the batch file
Double-click `run.bat` to start with default settings.

## Run at Startup

### Linux (systemd)

Create `~/.config/systemd/user/scholar-notify.service`:
```ini
[Unit]
Description=Scholar Notification Monitor

[Service]
ExecStart=/usr/bin/python3 /path/to/scholar_notify.py monitor -q "machine learning" -i 30
Restart=always

[Install]
WantedBy=default.target
```

Then: `systemctl --user enable --now scholar-notify`

### Windows (Task Scheduler)

1. Open Task Scheduler
2. Create Basic Task → "Scholar Monitor"
3. Trigger: At startup
4. Action: Start program → `python scholar_notify.py monitor -q "your topic"`

## Rate Limiting

Google Scholar may block requests if you query too often. Tips:
- Use longer intervals (60+ minutes)
- Monitor fewer queries at once
- Use a VPN if blocked

## Cache Location

Seen papers are stored in:
- Linux/macOS: `~/.scholar_notify/seen_papers.json`
- Windows: `C:\Users\<you>\.scholar_notify\seen_papers.json`

## License

MIT License

## Related Projects

- [scholar-feed](https://github.com/emcuttsy/scholar-feed) - RSS from Google Scholar alerts
- [Scholar-to-RSS](https://github.com/osnsyc/Scholar-to-RSS) - Uses Outlook email for alerts
