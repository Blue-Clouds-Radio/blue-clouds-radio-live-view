# Blue Clouds Radio Live View

A self-hosted **Now Playing** widget for radio desks, music players and local browser sources. Point it at a small JSON file and give it your own station name. The display works offline with Python 3.11+ and a modern browser. No packages, accounts or API keys required.

![Live View demo with fictional programme data](preview.png)

## Try it in a minute

Download the repository ZIP and extract it. On Windows, double-click **Start Live View.cmd** with Python on your PATH. Alternatively, open a terminal in this folder and run

    python -I -B liveview.py --open

Use `python3` if that is your Python command. Visit <http://127.0.0.1:8765/> on the same computer. The demo shows fictional titles and a moving clock. Press Ctrl+C in the terminal to stop it.

## Connect a player or station

Have your own player, playout software or script write a UTF-8 file named `now-playing.json`. This example creates a sample in the current directory with a fresh UTC timestamp. Use an empty directory if you already have a feed with that name.

```python
import json
from datetime import datetime, timezone
from pathlib import Path

sample = {
    "status": "playing",
    "track": "Evening Transmission",
    "artists": ["Studio One"],
    "progressMs": 42000,
    "durationMs": 240000,
    "observedAt": datetime.now(timezone.utc).isoformat(),
}
with Path("now-playing.json").open("x", encoding="utf-8") as output:
    json.dump(sample, output)
```

Start the widget with your file path. Stop any running demo first.

    python -I -B liveview.py --feed "now-playing.json" --station "Night Radio" --open

The sample expires after 35 seconds by design. For continuous display, have the producer replace the file atomically every 10 seconds with a fresh timestamp and current position. The browser checks every two seconds. The widget never writes to the feed or controls playback.

| Field | Behaviour |
| --- | --- |
| `status` | Use `playing` or `paused` for a title. Send just `{"status":"private"}`, `hidden`, `idle` or `offline` to clear details. |
| `track` or `title` | Required non-empty text for active items. |
| `artists` or `artist` | Optional array of names or one name. |
| `observedAt` | ISO 8601 timestamp with time zone for active items. Keep the clock accurate. |
| `durationMs`, `progressMs` | Optional integer milliseconds. Omit both for a live show without a timeline. Position defaults to zero and may not exceed duration. Maximum duration is 24 hours. |

**Signal unavailable** means the feed is missing, invalid, larger than 64 KiB, at least 35 seconds old, or more than five seconds in the future. A valid update restores the display automatically.

## Privacy and scope

Use a trusted regular file on a trusted computer. Any local user or application able to reach the loopback port can read the display. Put only information you intend to show in title, artist and station fields. Stop the server and close browser sources to withdraw access immediately.

The server listens only on IPv4 loopback. It has no administration routes or login. Do not expose it through a reverse proxy or port forwarding. For a browser source on this computer, try 920 × 460 at the URL above. Check your preview and rights to the displayed material before sharing. No provider integration, media or external artwork is included.

## Development

Run `python -B -m unittest -v` for local synthetic tests. The repository uses a file allowlist in `.gitignore` to keep local feeds and unrelated files out of commits. Update it deliberately when adding source files.

[MIT licence](LICENSE)
