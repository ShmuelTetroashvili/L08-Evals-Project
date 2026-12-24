# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "sentence-transformers",
#   "rapidfuzz",
# ]
# ///
"""Run the scaled-up translation-loop evaluation grid with safe resume."""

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

from agy_runner import JUDGE_MODEL
import judge_tools
from loop_io import (
    CONDITIONS,
    DEFAULT_SEEDS,
    case_key,
    load_completed_log,
    load_prompts,
    natural_key,
    parse_only_text,
    parse_seeds,
    safe_slug,
    write_csv,
)
from loop_worker import run_single_case


def _select_texts(only_texts: list[str] | None) -> list[Path]:
    all_files = sorted(Path("texts").glob("t*.txt"), key=lambda p: natural_key(p.stem))
    if not all_files:
        raise RuntimeError("No input files matching texts\\t*.txt found.")
    if only_texts is None:
        return all_files
    by_stem = {p.stem: p for p in all_files}
    missing = [name for name in only_texts if name not in by_stem]
    if missing:
        raise ValueError(f"Unknown --only-text: {', '.join(missing)}. Available: {', '.join(by_stem)}")
    return [by_stem[name] for name in only_texts]


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Run translation evaluation grid with safe resume.")
    parser.add_argument("--version", required=True, help="Prompt version directory under versions/")
    parser.add_argument("--workers", type=int, default=4, help="Parallel loop workers")
    parser.add_argument("--seeds", default=DEFAULT_SEEDS, help="Comma-separated noise seeds")
    parser.add_argument("--only-text", default=None, help="Optional text stem(s), e.g. t1 or t1,t6")
    parser.add_argument("--judge-model", default=JUDGE_MODEL, help="Model ID for the QA judge")
    parser.add_argument("--run-name", default=None, help="Optional output stem override")
    args = parser.parse_args(argv)

    seeds = parse_seeds(args.seeds)
    prompts = load_prompts(args.version)
    text_files = _select_texts(parse_only_text(args.only_text))

    if args.run_name:
        run_stem = args.run_name
    elif args.judge_model != JUDGE_MODEL:
        run_stem = f"{args.version}-{safe_slug(args.judge_model)}"
    else:
        run_stem = args.version

    log_path = Path("runs") / f"log-{run_stem}.jsonl"
    csv_path = Path("results") / f"{run_stem}.csv"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    completed = load_completed_log(log_path)

    all_tasks = [(tp, nt, lvl, s) for tp in text_files for nt, lvl in CONDITIONS for s in seeds]
    pending = [t for t in all_tasks if case_key(t[0].stem, t[1], t[2], t[3]) not in completed]
    skipped = len(all_tasks) - len(pending)

    print(
        f"Version={args.version} | judge_model={args.judge_model} | texts={[p.stem for p in text_files]} "
        f"| conditions={len(CONDITIONS)} | seeds={seeds}\nLog={log_path} | CSV={csv_path}\n"
        f"Grid={len(all_tasks)} | already_completed={skipped} | to_run={len(pending)}",
        flush=True,
    )
    if not pending:
        write_csv(csv_path, list(completed.values()), default_judge_model=args.judge_model)
        print(f"All {len(all_tasks)} requested cases are already completed. Synced {csv_path}.", flush=True)
        return 0

    agy_path = shutil.which("agy")
    if not agy_path:
        raise RuntimeError("Could not find 'agy' CLI on PATH.")

    print("Loading embedding model once at startup...", flush=True)
    judge_tools._load_model()

    io_lock = threading.Lock()
    newly_done: list[dict[str, Any]] = []
    failures: list[tuple[tuple[Path, str, float, int], Exception]] = []
    wall_start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {
            pool.submit(run_single_case, agy_path, prompts, tp, nt, lvl, s, args.judge_model): (tp, nt, lvl, s)
            for tp, nt, lvl, s in pending
        }
        for idx, fut in enumerate(as_completed(futs), start=1):
            task = futs[fut]
            try:
                rec = fut.result()
            except Exception as exc:
                failures.append((task, exc))
                print(f"[{idx}/{len(pending)}] FAILED {task[0].stem}_{task[1]}_{task[2]}_s{task[3]}: {exc}", file=sys.stderr, flush=True)
                continue
            with io_lock:
                with log_path.open("a", encoding="utf-8", newline="\n") as log_f:
                    log_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    log_f.flush()
                completed[case_key(rec["text"], rec["noise"], rec["level"], rec["seed"])] = rec
                newly_done.append(rec)
                print(
                    f"[{idx}/{len(pending)}] {rec['id']} ({rec['loop']}) | "
                    f"cos={rec['cosine_sim']:.3f} lev={rec['levenshtein_sim']:.3f} "
                    f"score={rec['judge_score']} ({rec['seconds']:.1f}s)",
                    flush=True,
                )

    write_csv(csv_path, list(completed.values()), default_judge_model=args.judge_model)
    wall = time.perf_counter() - wall_start
    print(
        f"\nDone version {args.version} (run={run_stem}): new={len(newly_done)} skipped={skipped} "
        f"failed={len(failures)} total_in_log={len(completed)} | calls={len(newly_done) * 4} | "
        f"input_tokens={sum(r['input_tokens'] for r in newly_done)} | "
        f"output_tokens={sum(r['output_tokens'] for r in newly_done)} | "
        f"thinking_tokens={sum(r['thinking_tokens'] for r in newly_done)} | "
        f"total_seconds={sum(r['seconds'] for r in newly_done):.1f}s (wall={wall:.1f}s)\n"
        f"Saved {log_path} and {csv_path}",
        flush=True,
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
