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
import sys
import threading
import urllib.parse
import webbrowser

BASE_DIR = Path(__file__).resolve().parent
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
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(path)
        done = sum(1 for r in rows if (r.get("human_kept") or "").strip().lower() in {"yes", "no"})
        return {"done": done, "total": len(rows)}


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>כלי תיוג אנושי עיוור — L08</title>
<style>
  :root {
    --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #f1f5f9;
    --muted: #94a3b8; --yes: #16a34a; --yes-bg: rgba(22,163,74,0.18);
    --no: #dc2626; --no-bg: rgba(220,38,38,0.18); --accent: #38bdf8;
    --diff-final: rgba(250, 204, 21, 0.25); --diff-orig: rgba(248, 113, 113, 0.22);
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.55;
  }
  .wrap { max-width: 1180px; margin: 0 auto; padding: 18px 20px 40px; }
  header {
    display: flex; flex-wrap: wrap; gap: 12px; align-items: center;
    justify-content: space-between; margin-bottom: 14px;
  }
  h1 { font-size: 1.25rem; margin: 0; }
  .tabs { display: flex; gap: 8px; }
  .tab {
    background: var(--card); color: var(--muted); border: 1px solid var(--border);
    padding: 8px 16px; border-radius: 10px; cursor: pointer; font-weight: 600; font-size: 0.95rem;
  }
  .tab.active { background: var(--accent); color: #0b1120; border-color: var(--accent); }
  .rubric {
    background: rgba(56,189,248,0.10); border: 1px solid rgba(56,189,248,0.35);
    border-radius: 10px; padding: 10px 14px; font-size: 0.92rem; margin-bottom: 14px;
    display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px; align-items: center;
  }
  .progress-row { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
  .bar { flex: 1; height: 10px; background: var(--card); border-radius: 99px; overflow: hidden; border: 1px solid var(--border); }
  .bar-fill { height: 100%; background: linear-gradient(90deg, var(--accent), var(--yes)); width: 0%; transition: width .2s; }
  .dots { display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 16px; }
  .dot {
    width: 28px; height: 26px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--card); color: var(--muted); font-size: 0.78rem; cursor: pointer;
    display: grid; place-items: center; font-weight: 600;
  }
  .dot.yes { background: var(--yes-bg); border-color: var(--yes); color: #86efac; }
  .dot.no { background: var(--no-bg); border-color: var(--no); color: #fca5a5; }
  .dot.current { outline: 2px solid var(--accent); outline-offset: 1px; color: #fff; }
  .cards { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 18px; }
  @media (max-width: 820px) { .cards { grid-template-columns: 1fr; } }
  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 16px 18px; min-height: 220px; display: flex; flex-direction: column;
  }
  .card-title {
    font-size: 0.85rem; color: var(--muted); margin-bottom: 10px;
    display: flex; justify-content: space-between; align-items: center;
    border-bottom: 1px solid var(--border); padding-bottom: 6px;
  }
  .text-box { font-size: 1.06rem; white-space: pre-wrap; flex: 1; }
  .hl-final { background: var(--diff-final); border-radius: 4px; padding: 0 2px; }
  .hl-orig { background: var(--diff-orig); border-radius: 4px; padding: 0 2px; }
  .actions {
    display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: center;
  }
  button.btn {
    border: none; border-radius: 12px; padding: 14px 28px; font-size: 1.05rem;
    font-weight: 700; cursor: pointer; transition: transform .08s, opacity .15s;
  }
  button.btn:active { transform: scale(0.98); }
  .btn-yes { background: var(--yes); color: #fff; min-width: 220px; }
  .btn-no { background: var(--no); color: #fff; min-width: 220px; }
  .btn-nav { background: var(--card); color: var(--text); border: 1px solid var(--border); padding: 12px 18px; font-size: 0.95rem; }
  .badge {
    display: inline-block; padding: 3px 10px; border-radius: 99px; font-size: 0.82rem; font-weight: 700;
  }
  .badge.yes { background: var(--yes-bg); color: #86efac; border: 1px solid var(--yes); }
  .badge.no { background: var(--no-bg); color: #fca5a5; border: 1px solid var(--no); }
  .badge.empty { background: #334155; color: #cbd5e1; }
  .done-banner {
    display: none; background: rgba(22,163,74,0.18); border: 1px solid var(--yes);
    border-radius: 12px; padding: 14px 18px; margin-bottom: 14px; text-align: center;
    font-weight: 600; color: #bbf7d0;
  }
  .controls-mini { display: flex; gap: 12px; align-items: center; font-size: 0.88rem; color: var(--muted); }
  .controls-mini label { cursor: pointer; display: flex; align-items: center; gap: 5px; }
  .kbd {
    background: #0f172a; border: 1px solid var(--border); border-radius: 5px;
    padding: 1px 6px; font-family: monospace; font-size: 0.82rem; color: #e2e8f0;
  }
  .toast {
    position: fixed; bottom: 16px; left: 16px; background: #0b1120; border: 1px solid var(--border);
    padding: 8px 14px; border-radius: 8px; font-size: 0.85rem; color: #86efac; opacity: 0; transition: opacity .2s;
  }
  .toast.show { opacity: 1; }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>🔍 תיוג אנושי עיוור — L08</h1>
    <div class="tabs">
      <button class="tab active" id="tab-a" onclick="switchSheet('a')">מתייג א׳ (human_a.csv)</button>
      <button class="tab" id="tab-b" onclick="switchSheet('b')">מתייג ב׳ (human_b.csv)</button>
    </div>
  </header>

  <div class="rubric">
    <div>
      <strong>האם המשמעות נשמרה?</strong>
      בדקו: ① משמעות כללית ② שמות ③ מספרים/תאריכים ④ שלילה (not / never / לא) ⑤ בלי מילים מומצאות או שיבושים.
    </div>
    <div class="controls-mini">
      <label><input type="checkbox" id="toggle-diff" checked onchange="render()" /> הדגש מילים שונות</label>
      <span>קיצורים: <span class="kbd">Y</span> כן · <span class="kbd">N</span> לא · <span class="kbd">Backspace</span> אחורה</span>
    </div>
  </div>

  <div class="done-banner" id="done-banner"></div>

  <div class="progress-row">
    <strong id="counter">0 / 40</strong>
    <div class="bar"><div class="bar-fill" id="bar-fill"></div></div>
    <span id="item-status"></span>
  </div>

  <div class="dots" id="dots"></div>

  <div class="cards">
    <div class="card">
      <div class="card-title">
        <span>📄 מקור (Original)</span>
        <span id="item-num">פריט 1 מתוך 40</span>
      </div>
      <div class="text-box" id="orig-text"></div>
    </div>
    <div class="card">
      <div class="card-title">
        <span>🔁 פלט בסוף המעגל (Final)</span>
        <span style="color:var(--muted);font-size:0.8rem;">עיוור — ללא רמת רעש או ציונים</span>
      </div>
      <div class="text-box" id="final-text"></div>
    </div>
  </div>

  <div class="actions">
    <button class="btn btn-nav" onclick="move(-1)">→ הקודם</button>
    <button class="btn btn-yes" onclick="mark('yes')">✓ כן — המשמעות נשמרה (Y)</button>
    <button class="btn btn-no" onclick="mark('no')">✗ לא — המשמעות נשברה (N)</button>
    <button class="btn btn-nav" onclick="move(1)">הבא ←</button>
  </div>
</div>
<div class="toast" id="toast">נשמר!</div>

<script>
let currentSheet = 'a';
let rows = [];
let idx = 0;

function isHebrew(s) { return /[\u0590-\u05FF]/.test(s || ''); }
function esc(s) {
  return (s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}
function normWord(w) {
  return w.toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '');
}
function highlightDiff(text, otherText, cls) {
  const otherSet = new Set((otherText || '').split(/\s+/).map(normWord).filter(Boolean));
  return (text || '').split(/(\s+)/).map(tok => {
    if (/^\s+$/.test(tok)) return tok;
    const nw = normWord(tok);
    if (nw && !otherSet.has(nw)) return `<span class="${cls}">${esc(tok)}</span>`;
    return esc(tok);
  }).join('');
}

async function switchSheet(sheet) {
  currentSheet = sheet;
  document.getElementById('tab-a').classList.toggle('active', sheet === 'a');
  document.getElementById('tab-b').classList.toggle('active', sheet === 'b');
  const res = await fetch('/api/rows?sheet=' + sheet);
  const data = await res.json();
  rows = data.rows;
  const firstEmpty = rows.findIndex(r => !r.human_kept);
  idx = firstEmpty >= 0 ? firstEmpty : 0;
  render();
}

function render() {
  if (!rows.length) return;
  const r = rows[idx];
  const done = rows.filter(x => x.human_kept === 'yes' || x.human_kept === 'no').length;
  document.getElementById('counter').textContent = `הושלמו ${done} / ${rows.length}`;
  document.getElementById('bar-fill').style.width = `${(done / rows.length) * 100}%`;
  document.getElementById('item-num').textContent = `פריט ${idx + 1} מתוך ${rows.length}`;

  const st = document.getElementById('item-status');
  if (r.human_kept === 'yes') st.innerHTML = '<span class="badge yes">סומן: כן (yes)</span>';
  else if (r.human_kept === 'no') st.innerHTML = '<span class="badge no">סומן: לא (no)</span>';
  else st.innerHTML = '<span class="badge empty">טרם סומן</span>';

  const banner = document.getElementById('done-banner');
  if (done === rows.length) {
    const other = currentSheet === 'a' ? 'מתייג ב׳ (human_b.csv)' : 'מתייג א׳ (human_a.csv)';
    banner.style.display = 'block';
    banner.textContent = `🎉 כל ${rows.length} הפריטים ב-human_${currentSheet}.csv סומנו ונשמרו! עכשיו אפשר לעבור אל ${other} או לחזור לצ׳אט ולהריץ agreement.py.`;
  } else {
    banner.style.display = 'none';
  }

  const origEl = document.getElementById('orig-text');
  const finalEl = document.getElementById('final-text');
  origEl.dir = isHebrew(r.original) ? 'rtl' : 'ltr';
  finalEl.dir = isHebrew(r.final) ? 'rtl' : 'ltr';

  if (document.getElementById('toggle-diff').checked) {
    origEl.innerHTML = highlightDiff(r.original, r.final, 'hl-orig');
    finalEl.innerHTML = highlightDiff(r.final, r.original, 'hl-final');
  } else {
    origEl.textContent = r.original;
    finalEl.textContent = r.final;
  }

  const dotsEl = document.getElementById('dots');
  dotsEl.innerHTML = rows.map((row, i) => {
    const cls = ['dot', row.human_kept || '', i === idx ? 'current' : ''].join(' ');
    return `<button class="${cls}" onclick="jump(${i})">${i + 1}</button>`;
  }).join('');
}

function jump(i) { idx = Math.max(0, Math.min(rows.length - 1, i)); render(); }
function move(d) { jump(idx + d); }

let toastTimer;
function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 900);
}

async function mark(val) {
  const targetIdx = idx;
  rows[targetIdx].human_kept = val;
  const res = await fetch('/api/label', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sheet: currentSheet, index: targetIdx, value: val }),
  });
  const info = await res.json();
  showToast(`נשמר ל-human_${currentSheet}.csv (${info.done}/${info.total})`);
  const nextEmpty = rows.findIndex((r, i) => i > targetIdx && !r.human_kept);
  if (nextEmpty >= 0) idx = nextEmpty;
  else if (targetIdx + 1 < rows.length) idx = targetIdx + 1;
  render();
}

document.addEventListener('keydown', (e) => {
  if (e.target.tagName === 'INPUT') return;
  const k = e.key.toLowerCase();
  if (k === 'y' || k === '1' || k === 'ט') { e.preventDefault(); mark('yes'); }
  else if (k === 'n' || k === '0' || k === 'מ') { e.preventDefault(); mark('no'); }
  else if (e.key === 'Backspace') { e.preventDefault(); move(-1); }
  else if (e.key === 'ArrowLeft') { e.preventDefault(); move(1); }
  else if (e.key === 'ArrowRight') { e.preventDefault(); move(-1); }
});

switchSheet('a');
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_json(self, obj: object, code: int = 200) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if parsed.path == "/api/rows":
            qs = urllib.parse.parse_qs(parsed.query)
            sheet = qs.get("sheet", ["a"])[0]
            if sheet not in SHEETS:
                self._send_json({"error": "unknown sheet"}, 400)
                return
            data = load_rows(sheet)
            # Blind view: intentionally omit row id (which encodes noise level)
            blind = [
                {
                    "original": r.get("original", ""),
                    "final": r.get("final", ""),
                    "human_kept": (r.get("human_kept") or "").strip().lower(),
                }
                for r in data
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
        index = int(body.get("index", -1))
        value = str(body.get("value", "")).strip().lower()
        if sheet not in SHEETS:
            self._send_json({"error": "unknown sheet"}, 400)
            return
        info = save_label(sheet, index, value)
        self._send_json(info)


def main() -> int:
    parser = argparse.ArgumentParser(description="Blind human labeling UI for L08.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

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
