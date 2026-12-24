# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Local blind human-labeling web UI for results/human_a.csv and results/human_b.csv."""

from __future__ import annotations

import argparse
import csv
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import urllib.parse
import webbrowser

BASE_DIR = Path(__file__).resolve().parent
HTML_PATH = BASE_DIR / "label_ui.html"
SHEETS = {
    "a": BASE_DIR / "results" / "human_a.csv",
    "b": BASE_DIR / "results" / "human_b.csv",
}
FIELDNAMES = ["id", "original", "final", "human_kept"]
FILE_LOCK = threading.Lock()


def load_rows(sheet_key: str) -> list[dict[str, str]]:
    path = SHEETS[sheet_key]
    with FILE_LOCK:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))


def save_label(sheet_key: str, index: int, value: str) -> dict[str, int]:
    if value not in {"yes", "no", ""}:
        raise ValueError(f"Invalid label: {value!r}")
    path = SHEETS[sheet_key]
    with FILE_LOCK:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        if not (0 <= index < len(rows)):
            raise IndexError(f"Row index out of range: {index}")
        rows[index]["human_kept"] = value
        tmp = path.with_suffix(".csv.tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(path)
        done = sum(1 for r in rows if (r.get("human_kept") or "").strip().lower() in {"yes", "no"})
        return {"done": done, "total": len(rows)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_bytes(self, raw: bytes, content_type: str, code: int = 200) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_json(self, obj: object, code: int = 200) -> None:
        self._send_bytes(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", code)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            self._send_bytes(HTML_PATH.read_bytes(), "text/html; charset=utf-8")
            return
        if parsed.path == "/api/rows":
            sheet = urllib.parse.parse_qs(parsed.query).get("sheet", ["a"])[0]
            if sheet not in SHEETS:
                self._send_json({"error": "unknown sheet"}, 400)
                return
            blind = [
                {
                    "original": r.get("original", ""),
                    "final": r.get("final", ""),
                    "human_kept": (r.get("human_kept") or "").strip().lower(),
                }
                for r in load_rows(sheet)
            ]
            self._send_json({"sheet": sheet, "rows": blind})
            return
        self.send_error(404)

    def do_POST(self) -> None:
        if self.path != "/api/label":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        sheet = body.get("sheet", "a")
        if sheet not in SHEETS:
            self._send_json({"error": "unknown sheet"}, 400)
            return
        info = save_label(sheet, int(body.get("index", -1)), str(body.get("value", "")).strip().lower())
        self._send_json(info)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Blind human labeling UI for L08.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Blind labeling UI running at {url} (Ctrl+C to stop)", flush=True)
    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
