"""Read private aggregate metrics and deliver durable notifications on the local dashboard."""
import json
import os
import re
import sqlite3
import threading
import time
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

INTERVAL = 15
DB_PATH = "/data/observe.sqlite"
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/dashboard.js": ("dashboard.js", "text/javascript; charset=utf-8"),
    "/dashboard.css": ("dashboard.css", "text/css; charset=utf-8"),
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


OPENER = build_opener(ProxyHandler({}), NoRedirect())


def sample(api, token):
    try:
        with OPENER.open(api + "/health", timeout=4) as response:
            ready = response.status == 200 and json.load(response)["status"] == "ok"
    except (URLError, OSError, ValueError, KeyError):
        ready = False
    try:
        request = Request(api + "/internal/ops-metrics", headers={"Authorization": "Bearer " + token})
        with OPENER.open(request, timeout=4) as response:
            metrics = json.load(response)
    except (URLError, OSError, ValueError):
        metrics = None
    return int(time.time()), ready, metrics


def save(db, timestamp, ready, metrics):
    notice = None
    with db:
        # A long collector outage resets the consecutive-sample count. An open
        # incident still needs an observed successful probe before it can recover.
        prior = db.execute("SELECT time, failures FROM samples ORDER BY time DESC LIMIT 1").fetchone()
        consecutive = prior[1] if prior and 0 <= timestamp - prior[0] <= 2 * INTERVAL else 0
        failures = 0 if ready else min(consecutive + 1, 3)
        db.execute("INSERT OR REPLACE INTO samples VALUES (?,?,?,?)",
                   (timestamp, int(ready), failures, json.dumps(metrics, separators=(",", ":"))))
        incident = db.execute("SELECT id FROM alerts WHERE recovered IS NULL").fetchone()
        if not incident and failures >= 3:
            db.execute("INSERT INTO alerts(fired) VALUES (?)", (timestamp,))
            notice = "firing"
        if incident and ready:
            db.execute("UPDATE alerts SET recovered=? WHERE id=?", (timestamp, incident[0]))
            notice = "resolved"
        db.execute("DELETE FROM samples WHERE time < ?", (timestamp - 86400,))
        db.execute("DELETE FROM alerts WHERE recovered < ?", (timestamp - 7 * 86400,))
    if notice:
        print(json.dumps({"alert": "ReadinessFailed", "status": notice, "time": timestamp, "dashboard": "/#alerts"}), flush=True)


def collect(api, token):
    while True:
        started = time.monotonic()
        timestamp, ready, metrics = sample(api, token)
        try:
            with closing(sqlite3.connect(DB_PATH)) as db:
                save(db, timestamp, ready, metrics)
        except sqlite3.Error:
            print('{"component":"observer","status":"storage_failed"}', flush=True)
        time.sleep(max(0, INTERVAL - (time.monotonic() - started)))


def timeline(hours):
    with closing(sqlite3.connect(DB_PATH)) as db:
        samples = [
            {"time": stamp, "ready": bool(ready), "metrics": json.loads(metrics)}
            for stamp, ready, metrics in db.execute(
                "SELECT time, ready, metrics FROM samples WHERE time>=? ORDER BY time",
                (int(time.time()) - hours * 3600,)
            )
        ]
        alerts = [
            {"id": id_, "fired": fired, "recovered": recovered, "dashboard": "/#alerts"}
            for id_, fired, recovered in db.execute(
                "SELECT id, fired, recovered FROM alerts ORDER BY id DESC LIMIT 50"
            )
        ]
    return {"samples": samples, "alerts": alerts}


class Handler(BaseHTTPRequestHandler):
    def write_response(self, status, content, media_type):
        self.send_response(status)
        self.send_header("Content-Type", media_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def record(self, status, value):
        self.write_response(status, json.dumps(value).encode(), "application/json")

    def do_GET(self):
        host = self.headers.get("Host", "").lower().split(":", 1)[0]
        if host not in {"127.0.0.1", "localhost"} or self.headers.get("Sec-Fetch-Site") == "cross-site":
            self.record(403, {"error": "forbidden"})
            return
        url = urlsplit(self.path)
        if url.path == "/timeline":
            choices = {"": 1, "hours=1": 1, "hours=6": 6, "hours=24": 24}
            if url.query not in choices:
                self.record(400, {"error": "invalid window"})
                return
            try:
                self.record(200, timeline(choices[url.query]))
            except sqlite3.Error:
                self.record(503, {"error": "samples unavailable"})
        elif url.path in STATIC_FILES and not url.query:
            path, media_type = STATIC_FILES[url.path]
            self.write_response(200, Path(path).read_bytes(), media_type)
        else:
            self.record(404, {"error": "not found"})

    def log_message(self, *_args):
        """Keep dashboard query strings out of logs."""


def main():
    token = os.environ.get("OPS_READ_TOKEN", "")
    port = os.environ.get("API_PORT", "")
    if re.fullmatch(r"[0-9a-f]{64}", token) is None or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise SystemExit("observe requires a valid OPS_READ_TOKEN and API_PORT")
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS samples(
              time INTEGER PRIMARY KEY, ready INTEGER NOT NULL,
              failures INTEGER NOT NULL, metrics TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS alerts(
              id INTEGER PRIMARY KEY, fired INTEGER NOT NULL, recovered INTEGER
            );
        """)
    threading.Thread(target=collect, args=("http://api:" + port, token), daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 9090), Handler).serve_forever()


if __name__ == "__main__":
    main()
