# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Paired permutation A/B test comparing two evaluation result CSVs (and optional human accuracy)."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from ab_report import format_report
from ab_stats import (
    compute_human_accuracy,
    load_by_key,
    paired_permutation_test,
    summarize_mp_agreement,
)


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
        help="Use a two-sided paired permutation test instead of one-sided (B > A)",
    )
    parser.add_argument(
        "--allow-subset",
        action="store_true",
        help="Pair on shared keys when one CSV is a subset of the other (e.g. A.csv vs B.csv)",
    )
    parser.add_argument("--out", type=Path, default=Path("results") / "ab.md")
    parser.add_argument("--title", default=None, help="Optional Markdown report title")
    args = parser.parse_args(argv)

    a_map = load_by_key(args.csv_a)
    b_map = load_by_key(args.csv_b)
    keys = sorted(set(a_map) & set(b_map))
    if not keys:
        raise RuntimeError(f"Pairing mismatch: A={len(a_map)}, B={len(b_map)}, shared=0")
    if not args.allow_subset and (len(keys) != len(a_map) or len(keys) != len(b_map)):
        raise RuntimeError(
            f"Pairing mismatch: A={len(a_map)}, B={len(b_map)}, shared={len(keys)} "
            "(pass --allow-subset to pair on shared keys)"
        )

    metric_names = [m.strip() for m in args.metrics.split(",") if m.strip()]
    results: dict[str, dict[str, float]] = {}
    for col in metric_names:
        va = [float(a_map[k][col]) for k in keys]
        vb = [float(b_map[k][col]) for k in keys]
        results[col] = paired_permutation_test(va, vb, two_sided=args.two_sided)

    human_note: str | None = None
    if args.human is not None:
        human_res, human_note = compute_human_accuracy(args.csv_a, args.csv_b, args.human, args.two_sided)
        if human_res is not None:
            results["accuracy_vs_human"] = human_res

    mp_agree_str = summarize_mp_agreement(a_map, b_map, keys, args.label_a, args.label_b)
    title = args.title or f"A/B Paired Permutation Test ({args.label_a} vs. {args.label_b})"
    report = format_report(
        title, args.label_a, args.label_b, len(keys), args.two_sided, results, mp_agree_str, human_note
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8", newline="\n")
    print(f"Saved {args.out}")
    print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
