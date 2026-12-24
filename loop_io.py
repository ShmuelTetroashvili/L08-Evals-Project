"""JSONL log resume, prompt loading, sorting, and CSV serialization for eval loops."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import re
import sys
from typing import Any

from agy_runner import is_hebrew_text

CONDITIONS: tuple[tuple[str, float], ...] = (
    ("none", 0.0),
    ("char", 0.1), ("char", 0.2), ("char", 0.3), ("char", 0.4), ("char", 0.5),
    ("word", 0.1), ("word", 0.2), ("word", 0.3), ("word", 0.4), ("word", 0.5),
)
DEFAULT_SEEDS = "42,43,44"
NOISE_ORDER = {"none": 0, "char": 1, "word": 2}
CSV_COLUMNS: tuple[str, ...] = (
    "id", "text", "source_lang", "noise", "level", "seed", "judge_model",
    "cosine_sim", "levenshtein_sim", "judge_score", "meaning_preserved",
    "input_tokens", "output_tokens", "thinking_tokens", "cost_usd", "seconds",
)
CaseKey = tuple[str, str, float, int]


def case_key(text: str, noise_type: str, level: float, seed: int) -> CaseKey:
    return (str(text), str(noise_type), round(float(level), 6), int(seed))


def natural_key(name: str) -> tuple[tuple[int, int | str], ...]:
    return tuple((0, int(p)) if p.isdigit() else (1, p) for p in re.findall(r"\d+|\D+", name))


def safe_slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-")


def parse_seeds(raw: str) -> list[int]:
    seeds: list[int] = []
    for part in raw.split(","):
        token = part.strip()
        if token and int(token) not in seeds:
            seeds.append(int(token))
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


def _iter_jsonl(path: Path) -> list[tuple[int, dict[str, Any]]]:
    if not path.exists():
        return []
    out: list[tuple[int, dict[str, Any]]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                print(f"Warning: skipping corrupt JSON line {line_no} in {path}: {exc}", file=sys.stderr, flush=True)
                continue
            if isinstance(rec, dict):
                out.append((line_no, rec))
    return out


def load_completed_log(log_path: Path) -> dict[CaseKey, dict[str, Any]]:
    completed: dict[CaseKey, dict[str, Any]] = {}
    for line_no, rec in _iter_jsonl(log_path):
        if not _is_completed_record(rec):
            print(f"Warning: skipping incomplete record on line {line_no} of {log_path}", file=sys.stderr, flush=True)
            continue
        completed[case_key(rec["text"], rec["noise"], rec["level"], rec["seed"])] = rec
    return completed


def load_jsonl_by_id(path: Path) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for _, rec in _iter_jsonl(path):
        if rec.get("id") and rec.get("judge_score") is not None and rec.get("final") is not None:
            records[str(rec["id"])] = rec
    return records


def record_sort_key(rec: dict[str, Any]) -> tuple[Any, ...]:
    return (
        natural_key(str(rec["text"])),
        NOISE_ORDER.get(str(rec["noise"]), 99),
        round(float(rec["level"]), 6),
        int(rec["seed"]),
    )


def write_csv(path: Path, records: list[dict[str, Any]], default_judge_model: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(records, key=record_sort_key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for rec in ordered:
            row = dict(rec)
            if not row.get("source_lang"):
                row["source_lang"] = "he" if is_hebrew_text(str(row.get("original") or "")) else "en"
            if not row.get("judge_model"):
                row["judge_model"] = default_judge_model
            writer.writerow({col: row.get(col, "") for col in CSV_COLUMNS})
