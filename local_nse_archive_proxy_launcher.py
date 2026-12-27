#!/usr/bin/env python3
"""
Minimal zero-dependency local server & NSE Archives proxy for Kastbhanjan Capital.
Put this file in the same folder as index.html and run:
    python server.py
"""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse
import gzip
import os
import threading
import urllib.error
import urllib.request
import webbrowser

HOST = "127.0.0.1"
PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_FILE = "kastbhanjan_capital_live_nse_archives_terminal (1).html"

ALLOWED_HOSTS = {"archives.nseindia.com", "nsearchives.nseindia.com"}
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/csv,text/plain,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, identity",
    "Referer": "https://www.nseindia.com/",
}

# Simple in-memory cache so re-checking a date is instant
CSV_CACHE = {}


class NSEProxyHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send_response(302)
            self.send_header("Location", "/" + quote(HTML_FILE))
            self.end_headers()
            return

        if parsed.path == "/api/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
            return

        if parsed.path != "/api/nse":
            return super().do_GET()

        params = parse_qs(parsed.query)
        target_url = params.get("url", [""])[0].strip()
        target = urlparse(target_url)

        # Strict allow-list: only HTTPS .csv files from official NSE archive hosts
        if (
            target.scheme != "https"
            or target.hostname not in ALLOWED_HOSTS
            or not target.path.lower().endswith(".csv")
        ):
            self.send_response(400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Invalid NSE archive CSV URL.")
            return

        # Serve from cache if already fetched during this session
        if target_url in CSV_CACHE:
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("X-Cache", "HIT")
            self.end_headers()
            self.wfile.write(CSV_CACHE[target_url])
            return

        # Try requested NSE archive host first, then fallback to alternate mirror
        alt_host = (
            "nsearchives.nseindia.com"
            if target.hostname == "archives.nseindia.com"
            else "archives.nseindia.com"
        )
        candidates = [target_url, target._replace(netloc=alt_host).geturl()]

        last_status = 502
        last_err = b"Unable to reach NSE archives."

        for url in candidates:
            req = urllib.request.Request(url, headers=HEADERS)
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    raw = resp.read()
                    if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                        raw = gzip.decompress(raw)

                    # Reject HTML error pages masquerading as 200 OK
                    preview = raw[:300].lstrip()
                    if preview.startswith(b"<"):
                        last_status = 404
                        last_err = b"NSE returned HTML instead of CSV."
                        continue

                    CSV_CACHE[target_url] = raw
                    self.send_response(200)
                    self.send_header("Content-Type", "text/csv; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(raw)
                    return
            except urllib.error.HTTPError as e:
                last_status = e.code
                last_err = f"NSE returned HTTP {e.code}".encode("utf-8")
            except Exception as e:
                last_status = 502
                last_err = str(e).encode("utf-8")

        self.send_response(last_status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(last_err)


def main():
    url = f"http://{HOST}:{PORT}/"
    server = ThreadingHTTPServer((HOST, PORT), NSEProxyHandler)
    print(f"Kastbhanjan Capital NSE Terminal running at {url}")
    print("Press Ctrl+C to stop.")

    # Auto-open browser once the server is listening
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()


if __name__ == "__main__":
    main()
