"""Blue Clouds Radio • read-only local Now Playing display."""
import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import time
import webbrowser

ROOT = Path(__file__).resolve().parent
ASSETS = {"/": ("index.html", "text/html"), "/widget.css": ("widget.css", "text/css"),
          "/widget.js": ("widget.js", "text/javascript"), "/sky.svg": ("sky.svg", "image/svg+xml")}
OFF = {"status": "offline"}


def label(value):
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:160]


def read_state(path, now):
    """Return only display fields from a fresh local feed."""
    try:
        if path.name != "now-playing.json" or path.is_symlink() or not path.is_file():
            return OFF
        with path.open("rb") as file:
            raw = file.read(65537)
        if len(raw) > 65536:
            return OFF
        data = json.loads(raw.decode("utf-8"))
        state = data["status"]
        if state in ("private", "hidden", "idle"):
            return {"status": state}
        if state not in ("playing", "paused"):
            return OFF
        observed = datetime.fromisoformat(data["observedAt"])
        if observed.tzinfo is None:
            return OFF
        age = (now - observed).total_seconds()
        duration = data.get("durationMs", 0)
        progress = data.get("progressMs", 0)
        if not -5 <= age < 35 or type(duration) is not int or type(progress) is not int:
            return OFF
        if not 0 <= progress <= duration <= 86400000:
            return OFF
        title = label(data.get("track") or data.get("title"))
        artists = data.get("artists", [data.get("artist")])
        if not title or not isinstance(artists, list):
            return OFF
        elapsed = int(max(0, age) * 1000) if state == "playing" else 0
        return {
            "status": state,
            "track": title,
            "artists": [label(a) for a in artists[:8] if label(a)],
            "durationMs": duration,
            "progressMs": min(duration, progress + elapsed),
            "ttl": int((35 - max(0, age)) * 1000),
        }
    except (OSError, KeyError, TypeError, ValueError, OverflowError, RecursionError):
        return OFF


def make_server(source=None, port=8765, station="Blue Clouds Radio"):
    started = time.monotonic()
    assets = {route: ((ROOT / name).read_bytes(), mime) for route, (name, mime) in ASSETS.items()}

    class View(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(4)

        def log_message(self, *args):
            pass  # Never record query strings, headers or playback.

        def send_error(self, code, *args, **kwargs):
            self.reply(code)

        def reply(self, code, body=b"", mime="text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
                             "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers()
            if body:
                self.wfile.write(body)

        def do_GET(self):
            expected = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get_all("Host") != [expected] or self.headers.get(
                    "Sec-Fetch-Site", "none") not in ("same-origin", "none"):
                return self.reply(403)
            if self.path in assets:
                return self.reply(200, *assets[self.path])
            if self.path != "/state":
                return self.reply(404)
            data = read_state(source, datetime.now(timezone.utc)) if source else {
                "demo": True, "status": "playing", "track": "Above the Pennines",
                "artists": ["Cloud Atlas", "North Loop"], "durationMs": 263000,
                "progressMs": int((94 + time.monotonic() - started) % 263 * 1000), "ttl": 6500}
            self.reply(200, json.dumps(dict(data, station=label(station) or "Now Playing")).encode(), "application/json")

    class LocalServer(ThreadingHTTPServer):
        allow_reuse_address = False

        def handle_error(self, request, client_address):
            print("Local request interrupted", file=sys.stderr)

    return LocalServer(("127.0.0.1", port), View)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", type=Path, help="Local JSON file named now-playing.json")
    parser.add_argument("--open", action="store_true", help="Open in the default browser")
    parser.add_argument("--station", default="Blue Clouds Radio", help="Public display name")
    args = parser.parse_args()
    if args.feed and (args.feed.name != "now-playing.json" or not args.feed.is_file() or args.feed.is_symlink()):
        parser.error("Choose a regular local now-playing.json file.")
    try:
        with make_server(args.feed, station=args.station) as server:
            print("Local feed" if args.feed else "Synthetic demo", "at http://127.0.0.1:8765/ | Ctrl+C to stop")
            if args.open:
                webbrowser.open("http://127.0.0.1:8765/")
            server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    except OSError:
        sys.exit("Cannot start Live View. Check the assets and whether port 8765 is already in use.")
