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

import matplotlib.pyplot as plt
import pandas as pd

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
        "threshold": thr,
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "errors": fp + fn,
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
    }


def recommend_threshold(sweep: list[dict[str, float | int]]) -> dict[str, float | int]:
    """Select the threshold maximizing F1, breaking ties by lowest total errors then lowest FP."""
    return max(
        sweep,
        key=lambda r: (
            round(float(r["f1"]), 6),
            -int(r["errors"]),
            -int(r["FP"]),
            float(r["threshold"]),
        ),
    )


def plot_threshold_curves(
    sweep: list[dict[str, float | int]],
    rec: dict[str, float | int],
    n_rows: int,
    out_path: Path,
) -> None:
    df = pd.DataFrame(sweep)
    fig, ax = plt.subplots(figsize=(8.6, 5.0))

    ax.plot(
        df["threshold"],
        df["FP"],
        marker="o",
        linewidth=2.2,
        markersize=7,
        color="#d62728",
        label="FP (bad translation wrongly accepted)",
    )
    ax.plot(
        df["threshold"],
        df["FN"],
        marker="s",
        linewidth=2.2,
        markersize=7,
        color="#1f77b4",
        label="FN (good translation wrongly rejected)",
    )
    ax.plot(
        df["threshold"],
        df["errors"],
        linestyle="--",
        marker="^",
        linewidth=1.5,
        markersize=5.5,
        color="#666666",
        alpha=0.8,
        label="Total errors (FP + FN)",
    )

    rec_t = float(rec["threshold"])
    ax.axvline(rec_t, color="#2ca02c", linestyle=":", linewidth=2.0, alpha=0.9)

    y_max = max(int(df["errors"].max()), int(df["FP"].max()), int(df["FN"].max()), 1)
    for _, row in df.iterrows():
        t = float(row["threshold"])
        fp = int(row["FP"])
        fn = int(row["FN"])
        if fp == fn:
            ax.annotate(f"{fp}", (t, fp), textcoords="offset points", xytext=(-7, 7), ha="center", fontsize=8, color="#d62728")
            ax.annotate(f"{fn}", (t, fn), textcoords="offset points", xytext=(7, 7), ha="center", fontsize=8, color="#1f77b4")
        else:
            fp_off = 8 if (fp > fn or (fp == 0 and fn >= 2)) else -13
            fn_off = 8 if (fn > fp or (fn == 0 and fp >= 2)) else -13
            ax.annotate(f"{fp}", (t, fp), textcoords="offset points", xytext=(0, fp_off), ha="center", fontsize=8, color="#d62728")
            ax.annotate(f"{fn}", (t, fn), textcoords="offset points", xytext=(0, fn_off), ha="center", fontsize=8, color="#1f77b4")

    ax.annotate(
        f"Recommended: {rec_t:.2f}\nFP={rec['FP']}, FN={rec['FN']}, F1={rec['f1']:.2f}",
        xy=(rec_t, y_max * 0.92),
        xytext=(rec_t - 0.11 if rec_t >= 0.85 else rec_t + 0.02, y_max * 0.86),
        fontsize=8.5,
        fontweight="bold",
        color="#1b5e20",
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "#eef8ee", "edgecolor": "#2ca02c", "alpha": 0.95},
    )

    ax.set_title(
        f"Cosine Similarity Threshold Sweep — FP vs. FN (n={n_rows} human-labeled cases)",
        fontsize=12,
        fontweight="bold",
    )
    ax.set_xlabel("Cosine Similarity Threshold (predict meaning kept if cosine_sim >= t)", fontsize=10)
    ax.set_ylabel("Error Count", fontsize=10)
    ax.set_xticks(list(THRESHOLDS))
    ax.set_xticklabels([f"{t:.2f}" for t in THRESHOLDS])
    ax.set_xlim(0.58, 0.97)
    ax.set_ylim(-0.6, y_max + max(2.0, y_max * 0.18))
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, frameon=True)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Sweep cosine_sim thresholds (0.60..0.95) against human labels and plot FP vs FN."
    )
    parser.add_argument(
        "--human",
        type=Path,
        default=Path("results") / "human_consensus.csv",
        help="Human-labeled CSV with columns id and human_kept (default: results\\human_consensus.csv)",
    )
    parser.add_argument(
        "--results",
        type=Path,
        default=Path("results") / "A.csv",
        help="Evaluation results CSV with columns id and cosine_sim (default: results\\A.csv)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("results") / "threshold.png",
        help="Output plot path (default: results\\threshold.png)",
    )
    args = parser.parse_args(argv)

    if not args.human.exists():
        print(
            f"ERROR: Human labels file not found: {args.human}\n"
            f"Fill results\\human_a.csv and results\\human_b.csv, run `uv run agreement.py` first "
            f"(or pass --human results\\human_a.csv).",
            file=sys.stderr,
        )
        return 1

    human_df = pd.read_csv(args.human, encoding="utf-8-sig")
    res_df = pd.read_csv(args.results, encoding="utf-8")
    merged = human_df.merge(res_df[["id", "cosine_sim"]], on="id", how="inner")
    if len(merged) != len(human_df):
        raise ValueError(
            f"Join mismatch: {len(merged)} matched out of {len(human_df)} rows in {args.human}."
        )

    parsed = [parse_optional_bool(v, rid) for v, rid in zip(merged["human_kept"], merged["id"])]
    merged["y_human"] = parsed
    unresolved = merged[merged["y_human"].isna()]
    valid = merged[merged["y_human"].notna()].copy()

    if valid.empty:
        print(
            f"ERROR: No resolved 'human_kept' labels ('yes'/'no') found in {args.human} "
            f"({len(unresolved)} blank/unresolved row(s)).\n"
            f"Please fill 'human_kept' with 'yes' or 'no' and re-run threshold.py.",
            file=sys.stderr,
        )
        return 1

    if not unresolved.empty:
        print(
            f"Warning: skipping {len(unresolved)} blank/RESOLVE row(s) in {args.human}: "
            f"{', '.join(unresolved['id'].tolist()[:8])}"
            f"{'...' if len(unresolved) > 8 else ''}",
            file=sys.stderr,
        )

    y_true = [bool(v) for v in valid["y_human"].tolist()]
    cosines = [float(v) for v in valid["cosine_sim"].tolist()]
    n_rows = len(y_true)
    n_pos = sum(y_true)
    n_neg = n_rows - n_pos

    sweep = [evaluate_threshold(y_true, cosines, thr) for thr in THRESHOLDS]
    rec = recommend_threshold(sweep)

    print(f"Cosine Threshold Sweep on {args.human} (n={n_rows}: yes={n_pos}, no={n_neg})\n")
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
        f"Trade-off: Lowering the threshold toward {low['threshold']:.2f} catches almost all good "
        f"translations (FN={low['FN']}) but lets {low['FP']} broken translations slip through (FP={low['FP']}). "
        f"Raising it toward {high['threshold']:.2f} suppresses false passes (FP={high['FP']}) at the cost of "
        f"rejecting {high['FN']} valid paraphrases (FN={high['FN']}). "
        f"t={rec['threshold']:.2f} gives the best F1 / error balance (tie-breaking in favor of fewer false passes)."
    )

    plot_threshold_curves(sweep, rec, n_rows, args.out)
    print(f"\nSaved {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
