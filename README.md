# KASTBHANJAN CAPITAL | Live NSE Archives Equity Terminal

A single-page equity terminal that loads end-of-day (EOD) market data from the official NSE India archives and renders market breadth, indices, a per-security deep dive, and a bhavcopy screener. It runs entirely on your machine with a small Python proxy that avoids browser CORS restrictions.

## Contents

| File | Purpose |
|---|---|
| `kastbhanjan_capital_live_nse_archives_terminal.html` | The terminal UI: layout, styling (Tailwind CDN), CSV parsing, rendering, and screener logic. |
| `local_nse_archive_proxy_launcher.py` | Zero-dependency Python HTTP server. Serves the HTML and proxies allow-listed NSE CSV files. |

## How It Works

```mermaid
flowchart LR
    B[Browser: terminal HTML] -- "GET /api/nse?url=..." --> P[Python proxy 127.0.0.1:8080]
    P -- "HTTPS, allow-listed CSV only" --> N[archives.nseindia.com / nsearchives.nseindia.com]
    N -- CSV --> P
    P -- CSV --> B
```

1. On load, the page checks `/api/health`. If the proxy responds, it runs in **Local Proxy** mode. Otherwise it runs in **Standalone** mode.
2. In Local Proxy mode, the page requests the bhavcopy for today's date. If that date is a weekend or has no file (holiday), it steps back up to 10 days, skipping weekends.
3. Once a bhavcopy is found, the page also fetches the indices file (`ind_close_all_DDMMYYYY.csv`) and the 52-week high/low file (`CM_52_wk_High_low_DDMMYYYY.csv`).
4. The session date is taken from the bhavcopy's `DATE1` column, not the filename, because holiday files repeat the previous session.
5. In Standalone mode, the page shows direct NSE CSV links. You can also drag and drop CSV files, or use **Load CSV**, to load data manually.

## Features

- **Market breadth:** includes advances and declines, computed from the bhavcopy.
- **Live ticker:** scrolling strip of indices and top securities.
- **Indices table:** from the indices file, capped at 60 rows.
- **Security view:** search an NSE symbol to see its session OHLC and a candle chart with VWAP.
- **Screener presets:** Turnover, Gainers, Losers, High Delivery, Closed Above VWAP, and REIT/InvIT. Results are capped at 60 rows.
- **Layouts and theme:** Editorial, Sidebar, and Bento layouts, plus a dark and light theme. The layout choice is saved in `localStorage`.

## Requirements

- Python 3.8 or newer. No third-party packages are needed; the script uses only the standard library.
- A modern browser (Chrome, Edge, or Firefox).
- Internet access to `cdn.tailwindcss.com` and `fonts.googleapis.com` for styling, and to the NSE archive hosts for data.

## How to Run

1. Put both files in the same folder. The Python script looks for the HTML file in its own directory.
2. Open a terminal in that folder.
3. Start the proxy:

   ```powershell
   python local_nse_archive_proxy_launcher.py
   ```

4. The terminal prints `Kastbhanjan Capital NSE Terminal running at http://127.0.0.1:8080/` and opens your default browser automatically.
5. Press `Ctrl+C` in the terminal to stop the server.

If port 8080 is already in use, change the `PORT` constant near the top of `local_nse_archive_proxy_launcher.py` and restart.

### Running the HTML without the proxy

Open the HTML file directly in a browser. The page runs in Standalone mode. Use the direct CSV links shown on the page, then drag and drop the files onto the page or use **Load CSV**.

## Proxy Endpoints

| Route | Description |
|---|---|
| `/` | Redirects to the terminal HTML. |
| `/api/health` | Returns `{"ok":true}`. Used by the page for proxy detection. |
| `/api/nse?url=<csv-url>` | Fetches an NSE CSV. Only HTTPS `.csv` URLs on `archives.nseindia.com` or `nsearchives.nseindia.com` are accepted. Returns 400 for anything else. |

Other paths are served as static files from the script's folder.

## Security and Behavior Notes

- The proxy binds to `127.0.0.1` only, so it is not reachable from other machines on your network.
- The allow-list blocks any other host, scheme, or non-CSV path.
- If one NSE mirror fails, the proxy retries the alternate mirror.
- Responses that are HTML instead of CSV are rejected with HTTP 404, even when NSE returns HTTP 200.
- Successful CSV responses are cached in memory for the life of the process. Restarting the proxy clears the cache.
- Data is for reference only and is not investment advice. Figures come from NSE EOD files and may be revised.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Status says "Standalone browser mode" | The proxy is not running. Start it with `python local_nse_archive_proxy_launcher.py` and reload the page. |
| "Could not retrieve NSE CSV for recent dates via local proxy" | NSE may be unreachable or the files for recent dates are not yet published. Check your connection, or load CSVs manually. |
| `python` is not recognized | Install Python from python.org, or use `py local_nse_archive_proxy_launcher.py` on Windows. |
| Browser does not open automatically | Open `http://127.0.0.1:8080/` manually. |
| Port already in use | Change `PORT` in the script. |

## Known Issues

- The standalone-mode message and empty-state text in the HTML tell users to run `python server.py`. The actual script is `local_nse_archive_proxy_launcher.py`, so the message is wrong. The script's own docstring has the same `server.py` mistake and also refers to `index.html`, which does not match the HTML filename. Use `python local_nse_archive_proxy_launcher.py` to start the proxy.
