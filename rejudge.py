# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Re-judge exact translated pairs from an existing log JSONL using a different judge model (safe resume)."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import json
from pathlib import Path
import re
import shutil
import sys
import threading
import time
from typing import Any

from loop_helpers import SCHEMA_PATH, _usage_tuple, call_agy, is_hebrew_text, parse_json_payload

NOISE_ORDER = {"none": 0, "char": 1, "word": 2}
CSV_COLUMNS: tuple[str, ...] = (
    "id",
    "text",
    "source_lang",
    "noise",
    "level",
    "seed",
    "judge_model",
    "cosine_sim",
    "levenshtein_sim",
    "judge_score",
    "meaning_preserved",
    "input_tokens",
    "output_tokens",
    "thinking_tokens",
    "cost_usd",
    "seconds",
)


def _natural_key(name: str) -> tuple[tuple[int, int | str], ...]:
    parts = re.findall(r"\d+|\D+", name)
    return tuple((0, int(p)) if p.isdigit() else (1, p) for p in parts)


def _record_sort_key(rec: dict[str, Any]) -> tuple[Any, ...]:
    return (
        _natural_key(str(rec["text"])),
        NOISE_ORDER.get(str(rec["noise"]), 99),
        round(float(rec["level"]), 6),
        int(rec["seed"]),
    )


def load_jsonl_by_id(path: Path) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return records
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                print(f"Warning: skipping corrupt JSON line {line_no} in {path}: {exc}", file=sys.stderr)
                continue
            if not isinstance(rec, dict) or not rec.get("id"):
                continue
            if rec.get("judge_score") is None or rec.get("final") is None:
                continue
            records[str(rec["id"])] = rec
    return records


def rejudge_one(
    agy_path: str, judge_prompt: str, src_rec: dict[str, Any], judge_model: str
) -> dict[str, Any]:
    original = str(src_rec["original"])
    final = str(src_rec["final"])
    cos_sim = src_rec["cosine_sim"]
    lev_sim = src_rec["levenshtein_sim"]

    judge_input = (
        f"{judge_prompt}\n\n"
        f"Precomputed metrics (do NOT run judge_tools.py):\n"
        f"- cosine_sim: {cos_sim}\n"
        f"- levenshtein_sim: {lev_sim}\n\n"
        f"ORIGINAL:\n{original}\n\nFINAL:\n{final}"
    )
    judge_data = call_agy(agy_path, judge_input, judge_model, json_schema=SCHEMA_PATH)
    verdict = judge_data.get("structured_output")
    if not isinstance(verdict, dict):
        verdict = parse_json_payload(str(judge_data.get("response") or ""))

    in_tok, out_tok, think_tok, secs = _usage_tuple(judge_data)
    out_rec = dict(src_rec)
    if not out_rec.get("source_lang"):
        out_rec["source_lang"] = "he" if is_hebrew_text(original) else "en"
    out_rec.update(
        {
            "judge_model": judge_model,
            "judge": verdict,
            "judge_score": verdict.get("score"),
            "meaning_preserved": verdict.get("meaning_preserved"),
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "thinking_tokens": think_tok,
            "cost_usd": 0.0,
            "seconds": round(secs, 3),
        }
    )
    return out_rec


def write_csv(path: Path, records: list[dict[str, Any]], judge_model: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(records, key=_record_sort_key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for rec in ordered:
            row = dict(rec)
            if not row.get("source_lang"):
                row["source_lang"] = "he" if is_hebrew_text(str(row.get("original") or "")) else "en"
            row.setdefault("judge_model", judge_model)
            writer.writerow({col: row.get(col, "") for col in CSV_COLUMNS})


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Re-judge translated pairs from a source log JSONL with another judge model."
    )
    parser.add_argument("--source-log", type=Path, default=Path("runs") / "log-A.jsonl")
    parser.add_argument("--judge-model", default="gemini-4-hydrogen-low")
    parser.add_argument("--out-log", type=Path, default=Path("runs") / "log-judge_light.jsonl")
    parser.add_argument("--out-csv", type=Path, default=Path("results") / "judge_light.csv")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args(argv)

    judge_prompt = (Path("versions") / "judge.md").read_text(encoding="utf-8").strip()
    source_records = load_jsonl_by_id(args.source_log)
    if not source_records:
        raise RuntimeError(f"No completed records found in {args.source_log}")

    completed = load_jsonl_by_id(args.out_log)
    ordered_src = sorted(source_records.values(), key=_record_sort_key)
    pending = [rec for rec in ordered_src if str(rec["id"]) not in completed]
    skipped = len(ordered_src) - len(pending)

    print(
        f"Re-judging {args.source_log} -> judge_model={args.judge_model}\n"
        f"Log={args.out_log} | CSV={args.out_csv}\n"
        f"Total={len(ordered_src)} | already_completed={skipped} | to_run={len(pending)}",
        flush=True,
    )

    if not pending:
        write_csv(args.out_csv, list(completed.values()), args.judge_model)
        print(f"All {len(ordered_src)} cases already re-judged. Synced {args.out_csv}.", flush=True)
        return 0

    agy_path = shutil.which("agy")
    if not agy_path:
        raise RuntimeError("Could not find 'agy' CLI on PATH.")

    args.out_log.parent.mkdir(parents=True, exist_ok=True)
    io_lock = threading.Lock()
    newly_done: list[dict[str, Any]] = []
    failures: list[tuple[str, Exception]] = []
    wall_start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        future_to_id = {
            pool.submit(rejudge_one, agy_path, judge_prompt, rec, args.judge_model): str(rec["id"])
            for rec in pending
        }
        done_count = 0
        total_pending = len(pending)
        for fut in as_completed(future_to_id):
            rid = future_to_id[fut]
            done_count += 1
            try:
                rec = fut.result()
            except Exception as exc:
                failures.append((rid, exc))
                print(f"[{done_count}/{total_pending}] FAILED {rid}: {exc}", file=sys.stderr, flush=True)
                continue

            with io_lock:
                with args.out_log.open("a", encoding="utf-8") as log_f:
                    log_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    log_f.flush()
                completed[rid] = rec
                newly_done.append(rec)
                print(
                    f"[{done_count}/{total_pending}] {rid} | "
                    f"score={rec['judge_score']} kept={rec['meaning_preserved']} ({rec['seconds']:.1f}s)",
                    flush=True,
                )

    write_csv(args.out_csv, list(completed.values()), args.judge_model)
    wall_secs = time.perf_counter() - wall_start
    total_in = sum(r["input_tokens"] for r in newly_done)
    total_out = sum(r["output_tokens"] for r in newly_done)
    total_think = sum(r["thinking_tokens"] for r in newly_done)
    total_secs = sum(r["seconds"] for r in newly_done)
    print(
        f"\nDone re-judging ({args.judge_model}): new={len(newly_done)} skipped={skipped} "
        f"failed={len(failures)} total_in_log={len(completed)} | calls={len(newly_done)} | "
        f"input_tokens={total_in} | output_tokens={total_out} | thinking_tokens={total_think} | "
        f"total_seconds={total_secs:.1f}s (wall={wall_secs:.1f}s)\n"
        f"Saved {args.out_log} and {args.out_csv}",
        flush=True,
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
