"""CSV loading and paired permutation test helpers for ab_test.py."""

from __future__ import annotations

import csv
from pathlib import Path
import random
import statistics

N_PERMS = 10_000
SEED = 0
ALPHA = 0.05


def parse_bool_strict(val: object) -> bool | None:
    text = ("" if val is None else str(val)).strip().lower()
    if text in {"yes", "y", "true", "1"}:
        return True
    if text in {"no", "n", "false", "0"}:
        return False
    return None


def load_by_key(path: Path) -> dict[tuple[str, str, str, str], dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    out: dict[tuple[str, str, str, str], dict[str, str]] = {}
    for row in rows:
        seed_val = str(int(row["seed"])) if row.get("seed") not in (None, "") else "42"
        key = (row["text"], row["noise"], str(float(row["level"])), seed_val)
        out[key] = row
    return out


def load_by_id(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["id"]: row for row in csv.DictReader(handle)}


def paired_permutation_test(
    vals_a: list[float],
    vals_b: list[float],
    n_perms: int = N_PERMS,
    seed: int = SEED,
    two_sided: bool = False,
) -> dict[str, float]:
    diffs = [b - a for a, b in zip(vals_a, vals_b)]
    n = len(diffs)
    mean_a = statistics.fmean(vals_a)
    mean_b = statistics.fmean(vals_b)
    mean_diff = statistics.fmean(diffs)
    sd_diff = statistics.stdev(diffs) if n > 1 else 0.0
    effect_size = mean_diff / sd_diff if sd_diff > 0 else 0.0

    rng = random.Random(seed)
    obs_sum = sum(diffs)
    tol = 1e-12
    extreme_count = 0
    if two_sided:
        obs_abs = abs(obs_sum)
        for _ in range(n_perms):
            perm_sum = sum(d if rng.getrandbits(1) else -d for d in diffs)
            if abs(perm_sum) >= obs_abs - tol:
                extreme_count += 1
    else:
        for _ in range(n_perms):
            perm_sum = sum(d if rng.getrandbits(1) else -d for d in diffs)
            if perm_sum >= obs_sum - tol:
                extreme_count += 1
    p_value = (extreme_count + 1) / (n_perms + 1)
    return {
        "n": float(n), "mean_a": mean_a, "mean_b": mean_b,
        "mean_diff": mean_diff, "sd_diff": sd_diff,
        "p_value": p_value, "effect_size": effect_size,
    }


def compute_human_accuracy(
    csv_a: Path, csv_b: Path, human_path: Path, two_sided: bool
) -> tuple[dict[str, float] | None, str | None]:
    if not human_path.exists():
        return None, (
            f"`accuracy_vs_human` pending: `{human_path}` does not exist yet "
            f"(fill `results\\human_a.csv` and `results\\human_b.csv`, run `uv run agreement.py`)."
        )
    a_by_id, b_by_id, h_by_id = load_by_id(csv_a), load_by_id(csv_b), load_by_id(human_path)
    acc_a: list[float] = []
    acc_b: list[float] = []
    for rid, hrow in h_by_id.items():
        yh = parse_bool_strict(hrow.get("human_kept"))
        if yh is None or rid not in a_by_id or rid not in b_by_id:
            continue
        ya = parse_bool_strict(a_by_id[rid].get("meaning_preserved"))
        yb = parse_bool_strict(b_by_id[rid].get("meaning_preserved"))
        if ya is None or yb is None:
            continue
        acc_a.append(1.0 if ya == yh else 0.0)
        acc_b.append(1.0 if yb == yh else 0.0)
    if acc_a:
        return paired_permutation_test(acc_a, acc_b, two_sided=two_sided), None
    return None, f"`accuracy_vs_human` pending: `{human_path}` has no resolved `yes`/`no` labels yet."


def summarize_mp_agreement(
    a_map: dict[tuple[str, str, str, str], dict[str, str]],
    b_map: dict[tuple[str, str, str, str], dict[str, str]],
    keys: list[tuple[str, str, str, str]],
    label_a: str,
    label_b: str,
) -> str:
    pairs = [
        (parse_bool_strict(a_map[k].get("meaning_preserved")), parse_bool_strict(b_map[k].get("meaning_preserved")))
        for k in keys
    ]
    valid = [(a, b) for a, b in pairs if a is not None and b is not None]
    if not valid:
        return ""
    agree_n = sum(a == b for a, b in valid)
    exact_n = sum(float(a_map[k]["judge_score"]) == float(b_map[k]["judge_score"]) for k in keys)
    return (
        f"Binary `meaning_preserved` agreement between {label_a} and {label_b}: "
        f"**{agree_n}/{len(valid)} ({agree_n / len(valid) * 100:.1f}%)**; "
        f"exact 1–5 `judge_score` match: **{exact_n}/{len(keys)} ({exact_n / len(keys) * 100:.1f}%)**."
    )
