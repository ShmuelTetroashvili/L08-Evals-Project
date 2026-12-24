# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "matplotlib",
#   "pandas",
# ]
# ///
"""Sweep cosine_sim thresholds against human labels, plot FP vs FN, and recommend an operating point."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import pandas as pd

from threshold_plot import plot_threshold_curves

THRESHOLDS: tuple[float, ...] = tuple(round(0.60 + 0.05 * i, 2) for i in range(8))


def parse_optional_bool(val: object, row_id: str) -> bool | None:
    if pd.isna(val):
        return None
    text = str(val).strip().lower()
    if not text or text == "resolve":
        return None
    if text in {"yes", "y", "true", "1"}:
        return True
    if text in {"no", "n", "false", "0"}:
        return False
    raise ValueError(f"Invalid 'human_kept' value {val!r} for row '{row_id}' (expected yes/no).")


def evaluate_threshold(y_true: list[bool], cosines: list[float], thr: float) -> dict[str, float | int]:
    y_pred = [c >= thr for c in cosines]
    tp = sum(t and p for t, p in zip(y_true, y_pred))
    fp = sum((not t) and p for t, p in zip(y_true, y_pred))
    fn = sum(t and (not p) for t, p in zip(y_true, y_pred))
    tn = sum((not t) and (not p) for t, p in zip(y_true, y_pred))
    n = tp + fp + fn + tn
    acc = (tp + tn) / n if n else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {
        "threshold": thr, "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "errors": fp + fn, "accuracy": acc, "precision": prec, "recall": rec, "f1": f1,
    }


def recommend_threshold(sweep: list[dict[str, float | int]]) -> dict[str, float | int]:
    """Select the threshold maximizing F1, breaking ties by lowest total errors then lowest FP."""
    return max(
        sweep,
        key=lambda r: (round(float(r["f1"]), 6), -int(r["errors"]), -int(r["FP"]), float(r["threshold"])),
    )


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Sweep cosine_sim thresholds (0.60..0.95) against human labels and plot FP vs FN."
    )
    parser.add_argument("--human", type=Path, default=Path("results") / "human_consensus.csv")
    parser.add_argument("--results", type=Path, default=Path("results") / "A.csv")
    parser.add_argument("--out", type=Path, default=Path("results") / "threshold.png")
    args = parser.parse_args(argv)

    if not args.human.exists():
        print(
            f"ERROR: Human labels file not found: {args.human}\n"
            f"Fill results\\human_a.csv and results\\human_b.csv, run `uv run agreement.py` first.",
            file=sys.stderr,
        )
        return 1

    human_df = pd.read_csv(args.human, encoding="utf-8-sig")
    res_df = pd.read_csv(args.results, encoding="utf-8")
    merged = human_df.merge(res_df[["id", "cosine_sim"]], on="id", how="inner")
    if len(merged) != len(human_df):
        raise ValueError(f"Join mismatch: {len(merged)} matched out of {len(human_df)} rows in {args.human}.")

    merged["y_human"] = [parse_optional_bool(v, rid) for v, rid in zip(merged["human_kept"], merged["id"])]
    unresolved = merged[merged["y_human"].isna()]
    valid = merged[merged["y_human"].notna()].copy()

    if valid.empty:
        print(f"ERROR: No resolved 'human_kept' labels found in {args.human}.", file=sys.stderr)
        return 1
    if not unresolved.empty:
        sample = ", ".join(unresolved["id"].tolist()[:8]) + ("..." if len(unresolved) > 8 else "")
        print(f"Warning: skipping {len(unresolved)} blank/RESOLVE row(s): {sample}", file=sys.stderr)

    y_true = [bool(v) for v in valid["y_human"].tolist()]
    cosines = [float(v) for v in valid["cosine_sim"].tolist()]
    n_rows, n_pos = len(y_true), sum(y_true)
    sweep = [evaluate_threshold(y_true, cosines, thr) for thr in THRESHOLDS]
    rec = recommend_threshold(sweep)

    print(f"Cosine Threshold Sweep on {args.human} (n={n_rows}: yes={n_pos}, no={n_rows - n_pos})\n")
    print(f"{'Thr':>5} | {'TP':>3} | {'FP':>3} | {'FN':>3} | {'TN':>3} | {'Err':>3} | {'Acc':>6} | {'Prec':>6} | {'Rec':>6} | {'F1':>6}")
    print("-" * 73)
    for row in sweep:
        mark = " <-- recommended" if row["threshold"] == rec["threshold"] else ""
        print(
            f"{row['threshold']:5.2f} | {row['TP']:3d} | {row['FP']:3d} | {row['FN']:3d} | {row['TN']:3d} | "
            f"{row['errors']:3d} | {row['accuracy']:6.3f} | {row['precision']:6.3f} | "
            f"{row['recall']:6.3f} | {row['f1']:6.3f}{mark}"
        )

    low, high = sweep[0], sweep[-1]
    print(
        f"\nRecommended threshold: cosine_sim >= {rec['threshold']:.2f} "
        f"(FP={rec['FP']}, FN={rec['FN']}, accuracy={rec['accuracy']:.3f}, "
        f"precision={rec['precision']:.3f}, recall={rec['recall']:.3f}, F1={rec['f1']:.3f})"
    )
    print(
        f"Trade-off: Lowering toward {low['threshold']:.2f} catches good translations (FN={low['FN']}) "
        f"but lets {low['FP']} broken ones slip through (FP={low['FP']}). Raising toward {high['threshold']:.2f} "
        f"suppresses false passes (FP={high['FP']}) at the cost of {high['FN']} rejected paraphrases (FN={high['FN']}). "
        f"t={rec['threshold']:.2f} gives the best F1 / error balance."
    )

    plot_threshold_curves(sweep, rec, n_rows, args.out, THRESHOLDS)
    print(f"\nSaved {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
