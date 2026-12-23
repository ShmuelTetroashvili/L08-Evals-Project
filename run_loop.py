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
import csv
import json
from pathlib import Path
import re
import shutil
import sys
import threading
import time
from typing import Any

import judge_tools
from loop_helpers import JUDGE_MODEL, is_hebrew_text, run_single_case

CONDITIONS: tuple[tuple[str, float], ...] = (
    ("none", 0.0),
    ("char", 0.1),
    ("char", 0.2),
    ("char", 0.3),
    ("char", 0.4),
    ("char", 0.5),
    ("word", 0.1),
    ("word", 0.2),
    ("word", 0.3),
    ("word", 0.4),
    ("word", 0.5),
)
DEFAULT_SEEDS = "42,43,44"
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

CaseKey = tuple[str, str, float, int]


def case_key(text: str, noise_type: str, level: float, seed: int) -> CaseKey:
    return (str(text), str(noise_type), round(float(level), 6), int(seed))


def _natural_key(name: str) -> tuple[tuple[int, int | str], ...]:
    parts = re.findall(r"\d+|\D+", name)
    return tuple((0, int(p)) if p.isdigit() else (1, p) for p in parts)


def _safe_slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-")


def parse_seeds(raw: str) -> list[int]:
    seeds: list[int] = []
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        val = int(token)
        if val not in seeds:
            seeds.append(val)
    if not seeds:
        raise ValueError(f"No valid integer seeds found in {raw!r}.")
    return seeds


def parse_only_text(raw: str | None) -> list[str] | None:
    if not raw:
        return None
    names: list[str] = []
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        if token.lower().endswith(".txt"):
            token = token[:-4]
        if token not in names:
            names.append(token)
    return names or None


def load_prompts(version: str) -> dict[str, str]:
    base = Path("versions") / version
    if not base.is_dir():
        raise FileNotFoundError(f"Prompt version directory not found: {base}")
    return {
        "fr": (base / "translator-fr.md").read_text(encoding="utf-8").strip(),
        "he": (base / "translator-he.md").read_text(encoding="utf-8").strip(),
        "en": (base / "translator-en.md").read_text(encoding="utf-8").strip(),
        "judge": (Path("versions") / "judge.md").read_text(encoding="utf-8").strip(),
    }


def _is_completed_record(rec: Any) -> bool:
    if not isinstance(rec, dict):
        return False
    required = ("text", "noise", "level", "seed", "final", "cosine_sim", "levenshtein_sim", "judge_score")
    return all(k in rec and rec[k] is not None for k in required)


def load_completed_log(log_path: Path) -> dict[CaseKey, dict[str, Any]]:
    completed: dict[CaseKey, dict[str, Any]] = {}
    if not log_path.exists():
        return completed
    with log_path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                print(
                    f"Warning: skipping corrupt JSON on line {line_no} of {log_path}: {exc}",
                    file=sys.stderr,
                    flush=True,
                )
                continue
            if not _is_completed_record(rec):
                print(
                    f"Warning: skipping incomplete record on line {line_no} of {log_path}",
                    file=sys.stderr,
                    flush=True,
                )
                continue
            key = case_key(rec["text"], rec["noise"], rec["level"], rec["seed"])
            completed[key] = rec
    return completed


def _normalize_csv_row(rec: dict[str, Any], default_judge_model: str) -> dict[str, Any]:
    row = dict(rec)
    if not row.get("source_lang"):
        orig = str(row.get("original") or "")
        row["source_lang"] = "he" if is_hebrew_text(orig) else "en"
    if not row.get("judge_model"):
        row["judge_model"] = default_judge_model
    return {col: row.get(col, "") for col in CSV_COLUMNS}


def _record_sort_key(rec: dict[str, Any]) -> tuple[Any, ...]:
    return (
        _natural_key(str(rec["text"])),
        NOISE_ORDER.get(str(rec["noise"]), 99),
        round(float(rec["level"]), 6),
        int(rec["seed"]),
    )


def write_csv(path: Path, records: list[dict[str, Any]], default_judge_model: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(records, key=_record_sort_key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for rec in ordered:
            writer.writerow(_normalize_csv_row(rec, default_judge_model))


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Run translation evaluation grid with safe resume.")
    parser.add_argument("--version", required=True, help="Prompt version directory under versions/ (e.g., A or B)")
    parser.add_argument("--workers", type=int, default=4, help="Parallel loop workers")
    parser.add_argument(
        "--seeds",
        default=DEFAULT_SEEDS,
        help="Comma-separated noise seeds (default: 42,43,44)",
    )
    parser.add_argument(
        "--only-text",
        default=None,
        help="Optional text stem(s) to run, e.g. t1 or t1,t6 (for pilot runs)",
    )
    parser.add_argument(
        "--judge-model",
        default=JUDGE_MODEL,
        help=f"Model ID for the independent QA judge (default: {JUDGE_MODEL})",
    )
    parser.add_argument(
        "--run-name",
        default=None,
        help="Optional output stem override for runs\\log-<name>.jsonl and results\\<name>.csv",
    )
    args = parser.parse_args(argv)

    seeds = parse_seeds(args.seeds)
    only_texts = parse_only_text(args.only_text)

    prompts = load_prompts(args.version)
    all_text_files = sorted(Path("texts").glob("t*.txt"), key=lambda p: _natural_key(p.stem))
    if not all_text_files:
        raise RuntimeError("No input files matching texts\\t*.txt found.")

    if only_texts is not None:
        by_stem = {p.stem: p for p in all_text_files}
        missing_names = [name for name in only_texts if name not in by_stem]
        if missing_names:
            avail = ", ".join(by_stem)
            raise ValueError(
                f"Unknown --only-text value(s): {', '.join(missing_names)}. Available: {avail}"
            )
        text_files = [by_stem[name] for name in only_texts]
    else:
        text_files = all_text_files

    if args.run_name:
        run_stem = args.run_name
    elif args.judge_model != JUDGE_MODEL:
        run_stem = f"{args.version}-{_safe_slug(args.judge_model)}"
    else:
        run_stem = args.version

    log_path = Path("runs") / f"log-{run_stem}.jsonl"
    csv_path = Path("results") / f"{run_stem}.csv"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    completed = load_completed_log(log_path)

    all_tasks: list[tuple[Path, str, float, int]] = [
        (tp, ntype, lvl, seed)
        for tp in text_files
        for ntype, lvl in CONDITIONS
        for seed in seeds
    ]
    pending_tasks = [
        task for task in all_tasks
        if case_key(task[0].stem, task[1], task[2], task[3]) not in completed
    ]
    skipped_count = len(all_tasks) - len(pending_tasks)

    print(
        f"Version={args.version} | judge_model={args.judge_model} | "
        f"texts={[p.stem for p in text_files]} | conditions={len(CONDITIONS)} | seeds={seeds}\n"
        f"Log={log_path} | CSV={csv_path}\n"
        f"Grid={len(all_tasks)} | already_completed={skipped_count} | to_run={len(pending_tasks)}",
        flush=True,
    )

    if not pending_tasks:
        write_csv(csv_path, list(completed.values()), default_judge_model=args.judge_model)
        print(
            f"All {len(all_tasks)} requested cases are already completed. "
            f"Synced {csv_path} ({len(completed)} total rows).",
            flush=True,
        )
        return 0

    agy_path = shutil.which("agy")
    if not agy_path:
        raise RuntimeError("Could not find 'agy' CLI on PATH.")

    print("Loading embedding model once at startup...", flush=True)
    judge_tools._load_model()

    io_lock = threading.Lock()
    newly_completed: list[dict[str, Any]] = []
    failures: list[tuple[tuple[Path, str, float, int], Exception]] = []
    wall_start = time.perf_counter()

    def _worker(item: tuple[Path, str, float, int]) -> dict[str, Any]:
        tp, ntype, lvl, seed = item
        return run_single_case(
            agy_path,
            prompts,
            tp,
            ntype,
            lvl,
            seed,
            judge_model=args.judge_model,
        )

    total_pending = len(pending_tasks)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        future_to_task = {pool.submit(_worker, item): item for item in pending_tasks}
        done_count = 0
        for fut in as_completed(future_to_task):
            task = future_to_task[fut]
            done_count += 1
            try:
                rec = fut.result()
            except Exception as exc:
                failures.append((task, exc))
                tp, ntype, lvl, seed = task
                print(
                    f"[{done_count}/{total_pending}] FAILED {tp.stem}_{ntype}_{lvl}_s{seed}: {exc}",
                    file=sys.stderr,
                    flush=True,
                )
                continue

            key = case_key(rec["text"], rec["noise"], rec["level"], rec["seed"])
            with io_lock:
                with log_path.open("a", encoding="utf-8") as log_f:
                    log_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    log_f.flush()
                completed[key] = rec
                newly_completed.append(rec)
                print(
                    f"[{done_count}/{total_pending}] {rec['id']} ({rec['loop']}) | "
                    f"cos={rec['cosine_sim']:.3f} lev={rec['levenshtein_sim']:.3f} "
                    f"score={rec['judge_score']} ({rec['seconds']:.1f}s)",
                    flush=True,
                )

    write_csv(csv_path, list(completed.values()), default_judge_model=args.judge_model)

    wall_secs = time.perf_counter() - wall_start
    total_calls = len(newly_completed) * 4
    total_in = sum(r["input_tokens"] for r in newly_completed)
    total_out = sum(r["output_tokens"] for r in newly_completed)
    total_think = sum(r["thinking_tokens"] for r in newly_completed)
    total_secs = sum(r["seconds"] for r in newly_completed)

    print(
        f"\nDone version {args.version} (run={run_stem}): "
        f"new={len(newly_completed)} skipped={skipped_count} failed={len(failures)} "
        f"total_in_log={len(completed)} | calls={total_calls} | "
        f"input_tokens={total_in} | output_tokens={total_out} | "
        f"thinking_tokens={total_think} | "
        f"total_seconds={total_secs:.1f}s (wall={wall_secs:.1f}s)\n"
        f"Saved {log_path} and {csv_path}",
        flush=True,
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
