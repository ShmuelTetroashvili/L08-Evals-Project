# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Re-judge translated pairs from an existing log JSONL using a different judge model (safe resume)."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import shutil
import sys
import threading
import time
from typing import Any

from loop_io import load_jsonl_by_id, record_sort_key, write_csv
from loop_worker import rejudge_one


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
    ordered_src = sorted(source_records.values(), key=record_sort_key)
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
        futs = {
            pool.submit(rejudge_one, agy_path, judge_prompt, rec, args.judge_model): str(rec["id"])
            for rec in pending
        }
        for idx, fut in enumerate(as_completed(futs), start=1):
            rid = futs[fut]
            try:
                rec = fut.result()
            except Exception as exc:
                failures.append((rid, exc))
                print(f"[{idx}/{len(pending)}] FAILED {rid}: {exc}", file=sys.stderr, flush=True)
                continue
            with io_lock:
                with args.out_log.open("a", encoding="utf-8", newline="\n") as log_f:
                    log_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    log_f.flush()
                completed[rid] = rec
                newly_done.append(rec)
                print(
                    f"[{idx}/{len(pending)}] {rid} | "
                    f"score={rec['judge_score']} kept={rec['meaning_preserved']} ({rec['seconds']:.1f}s)",
                    flush=True,
                )

    write_csv(args.out_csv, list(completed.values()), args.judge_model)
    wall = time.perf_counter() - wall_start
    print(
        f"\nDone re-judging ({args.judge_model}): new={len(newly_done)} skipped={skipped} "
        f"failed={len(failures)} total_in_log={len(completed)} | calls={len(newly_done)} | "
        f"input_tokens={sum(r['input_tokens'] for r in newly_done)} | "
        f"output_tokens={sum(r['output_tokens'] for r in newly_done)} | "
        f"thinking_tokens={sum(r['thinking_tokens'] for r in newly_done)} | "
        f"total_seconds={sum(r['seconds'] for r in newly_done):.1f}s (wall={wall:.1f}s)\n"
        f"Saved {args.out_log} and {args.out_csv}",
        flush=True,
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
