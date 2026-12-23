# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Paired permutation A/B test comparing two evaluation result CSVs (and optional human accuracy)."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import random
import statistics
import sys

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
        "n": float(n),
        "mean_a": mean_a,
        "mean_b": mean_b,
        "mean_diff": mean_diff,
        "sd_diff": sd_diff,
        "p_value": p_value,
        "effect_size": effect_size,
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Run paired permutation A/B test on evaluation CSVs.")
    parser.add_argument("--csv-a", type=Path, default=Path("results") / "A.csv")
    parser.add_argument("--csv-b", type=Path, default=Path("results") / "B.csv")
    parser.add_argument("--label-a", default="Version A")
    parser.add_argument("--label-b", default="Version B")
    parser.add_argument(
        "--metrics",
        default="judge_score,cosine_sim",
        help="Comma-separated numeric columns to compare (default: judge_score,cosine_sim)",
    )
    parser.add_argument(
        "--human",
        type=Path,
        default=None,
        help="Optional human-labeled CSV (id, human_kept) to also test accuracy_vs_human",
    )
    parser.add_argument(
        "--two-sided",
        action="store_true",
        help="Use a two-sided paired permutation test (H0: mean(B - A) = 0) instead of one-sided (B > A)",
    )
    parser.add_argument("--out", type=Path, default=Path("results") / "ab.md")
    parser.add_argument("--title", default=None, help="Optional Markdown report title")
    args = parser.parse_args(argv)

    a_map = load_by_key(args.csv_a)
    b_map = load_by_key(args.csv_b)
    keys = sorted(set(a_map) & set(b_map))
    if not keys or len(keys) != len(a_map) or len(keys) != len(b_map):
        raise RuntimeError(
            f"Pairing mismatch: A={len(a_map)}, B={len(b_map)}, shared={len(keys)}"
        )

    metric_names = [m.strip() for m in args.metrics.split(",") if m.strip()]
    results: dict[str, dict[str, float]] = {}
    for col in metric_names:
        va = [float(a_map[k][col]) for k in keys]
        vb = [float(b_map[k][col]) for k in keys]
        results[col] = paired_permutation_test(va, vb, two_sided=args.two_sided)

    # Optional human accuracy comparison
    human_note: str | None = None
    if args.human is not None:
        if not args.human.exists():
            human_note = (
                f"`accuracy_vs_human` pending: `{args.human}` does not exist yet "
                f"(fill `results\\human_a.csv` and `results\\human_b.csv`, run `uv run agreement.py`, then re-run `ab_test.py`)."
            )
        else:
            a_by_id = load_by_id(args.csv_a)
            b_by_id = load_by_id(args.csv_b)
            h_by_id = load_by_id(args.human)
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
                results["accuracy_vs_human"] = paired_permutation_test(
                    acc_a, acc_b, two_sided=args.two_sided
                )
            else:
                human_note = (
                    f"`accuracy_vs_human` pending: `{args.human}` has no resolved `yes`/`no` labels in `human_kept` yet."
                )

    # Secondary agreement summary on meaning_preserved (useful when comparing two judges)
    mp_pairs = [
        (parse_bool_strict(a_map[k].get("meaning_preserved")), parse_bool_strict(b_map[k].get("meaning_preserved")))
        for k in keys
    ]
    valid_mp = [(a, b) for a, b in mp_pairs if a is not None and b is not None]
    mp_agree_str = ""
    if valid_mp:
        agree_n = sum(a == b for a, b in valid_mp)
        exact_score_agree = sum(
            float(a_map[k]["judge_score"]) == float(b_map[k]["judge_score"]) for k in keys
        )
        mp_agree_str = (
            f"Binary `meaning_preserved` agreement between {args.label_a} and {args.label_b}: "
            f"**{agree_n}/{len(valid_mp)} ({agree_n / len(valid_mp) * 100:.1f}%)**; "
            f"exact 1–5 `judge_score` match: **{exact_score_agree}/{len(keys)} ({exact_score_agree / len(keys) * 100:.1f}%)**."
        )

    side_label = "Two-sided" if args.two_sided else "One-sided"
    if args.two_sided:
        h0_text = (
            f"There is no systematic difference between {args.label_b} and {args.label_a} "
            f"(two-sided paired permutation test, mean({args.label_b} - {args.label_a}) = 0, "
            f"{N_PERMS:,} random sign flips, seed={SEED}, n={len(keys)} paired conditions)."
        )
    else:
        h0_text = (
            f"{args.label_b} is not better than {args.label_a} "
            f"(one-sided paired permutation test, {args.label_b} > {args.label_a}, "
            f"{N_PERMS:,} random sign flips, seed={SEED}, n={len(keys)} paired conditions)."
        )

    sig = [name for name, res in results.items() if res["p_value"] < ALPHA]
    if args.two_sided:
        if sig:
            parts = [
                f"`{m}` (mean diff {results[m]['mean_diff']:+.4f}, p={results[m]['p_value']:.4f}, d={results[m]['effect_size']:+.4f})"
                for m in sig
            ]
            conclusion = (
                f"We reject H0 at alpha={ALPHA}: {args.label_b} differs significantly from {args.label_a} on "
                + " and ".join(parts)
                + "."
            )
        else:
            parts = [
                f"`{m}` (mean diff {results[m]['mean_diff']:+.4f}, p={results[m]['p_value']:.4f}, d={results[m]['effect_size']:+.4f})"
                for m in results
            ]
            conclusion = (
                f"We fail to reject H0 at alpha={ALPHA}: no statistically significant difference was found between "
                f"{args.label_b} and {args.label_a} on " + " or ".join(parts) + "."
            )
    else:
        if len(sig) == len(results):
            parts = [f"`{m}` (p={results[m]['p_value']:.4f})" for m in results]
            conclusion = (
                f"We reject H0 at alpha={ALPHA}: {args.label_b} significantly outperforms {args.label_a} on "
                + " and ".join(parts)
                + "."
            )
        elif sig:
            nonsig = [m for m in results if m not in sig]
            conclusion = (
                f"We reject H0 for {', '.join(sig)} (p<{ALPHA}), but fail to reject H0 for "
                f"{', '.join(nonsig)}, showing mixed evidence for {args.label_b} over {args.label_a}."
            )
        else:
            parts = [
                f"`{m}` (mean diff {results[m]['mean_diff']:+.4f}, p={results[m]['p_value']:.4f})"
                for m in results
            ]
            conclusion = (
                f"We fail to reject H0 at alpha={ALPHA}: neither "
                + " nor ".join(parts)
                + f" shows a statistically significant improvement for {args.label_b} over {args.label_a}."
            )

    title = args.title or f"A/B Paired Permutation Test ({args.label_a} vs. {args.label_b})"
    lines = [
        f"# {title}",
        "",
        f"**H0:** {h0_text}",
        "",
        f"| Metric | n | Mean ({args.label_a}) | Mean ({args.label_b}) | Mean Diff (B - A) | {side_label} p-value | Effect Size (mean diff / sd diff) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, res in results.items():
        lines.append(
            f"| `{name}` | {int(res['n'])} | {res['mean_a']:.4f} | {res['mean_b']:.4f} | "
            f"{res['mean_diff']:+.4f} | {res['p_value']:.4f} | {res['effect_size']:+.4f} |"
        )
    if mp_agree_str:
        lines.extend(["", mp_agree_str])
    if human_note:
        lines.extend(["", f"**Human-label accuracy note:** {human_note}"])
    lines.extend(["", f"**Conclusion:** {conclusion}", ""])

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved {args.out}")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
