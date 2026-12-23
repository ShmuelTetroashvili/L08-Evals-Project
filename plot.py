# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "matplotlib",
#   "pandas",
# ]
# ///
"""Plot mean +/- SD (across seeds) translation-evaluation metrics across noise levels."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


METRIC_SPECS: tuple[tuple[str, str, str, str, int], ...] = (
    ("cosine_sim", "cosine_sim", "o", "#1f77b4", -13),
    ("levenshtein_sim", "levenshtein_sim", "s", "#ff7f0e", 8),
    ("judge_norm", "judge_score / 5", "^", "#2ca02c", 8),
)
METRIC_COLS = [m[0] for m in METRIC_SPECS]


def aggregate_by_seed(sub: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Compute per-level mean and SD across seeds (averaging across texts per seed first)."""
    work = sub.copy()
    if "seed" not in work.columns or work["seed"].isna().all():
        work["seed"] = 0

    n_seeds = int(work["seed"].nunique())
    per_seed = (
        work.groupby(["level_pct", "seed"], as_index=False)[METRIC_COLS]
        .mean()
    )
    grouped = per_seed.groupby("level_pct", as_index=False)[METRIC_COLS].agg(["mean", "std"])
    # Flatten MultiIndex columns: ("cosine_sim", "mean") -> "cosine_sim_mean"
    flat_cols = [
        "level_pct" if col[0] == "level_pct" else f"{col[0]}_{col[1]}"
        for col in grouped.columns
    ]
    grouped.columns = flat_cols
    for col in METRIC_COLS:
        grouped[f"{col}_std"] = grouped[f"{col}_std"].fillna(0.0)
    return grouped.sort_values("level_pct").reset_index(drop=True), n_seeds


def plot_noise_curves(csv_path: Path, out_path: Path, title_label: str) -> None:
    df = pd.read_csv(csv_path, encoding="utf-8")
    df["judge_norm"] = df["judge_score"] / 5.0
    df["level_pct"] = (df["level"].astype(float) * 100.0).round(4)

    n_texts = int(df["text"].nunique()) if "text" in df.columns else 0
    has_seed_col = "seed" in df.columns and not df["seed"].isna().all()
    total_seeds = int(df["seed"].nunique()) if has_seed_col else 1

    baseline = df[df["noise"] == "none"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.0), sharey=True)
    panels = [("char", "Character Noise"), ("word", "Word Noise")]

    for ax, (noise_type, panel_title) in zip(axes, panels):
        sub = pd.concat([baseline, df[df["noise"] == noise_type]], ignore_index=True)
        if sub.empty:
            ax.set_title(f"{panel_title} (no data)", fontsize=12, fontweight="bold")
            continue

        grouped, panel_seeds = aggregate_by_seed(sub)
        x_vals = grouped["level_pct"]

        for col, label, marker, color, _ in METRIC_SPECS:
            means = grouped[f"{col}_mean"]
            sds = grouped[f"{col}_std"]
            lower = (means - sds).clip(lower=0.0, upper=1.0)
            upper = (means + sds).clip(lower=0.0, upper=1.0)

            ax.fill_between(x_vals, lower, upper, color=color, alpha=0.14, linewidth=0)
            if panel_seeds > 1:
                ax.errorbar(
                    x_vals,
                    means,
                    yerr=sds,
                    fmt=f"-{marker}",
                    linewidth=2.0,
                    markersize=6.5,
                    capsize=3.5,
                    elinewidth=1.2,
                    color=color,
                    label=label,
                )
            else:
                ax.plot(
                    x_vals,
                    means,
                    marker=marker,
                    linewidth=2.0,
                    markersize=6.5,
                    color=color,
                    label=label,
                )

        # Place value annotations per x-level with simple vertical de-overlapping.
        min_gap = 0.055
        for row_idx in range(len(grouped)):
            x_val = float(grouped.loc[row_idx, "level_pct"])
            pts = sorted(
                (
                    (float(grouped.loc[row_idx, f"{col}_mean"]), color)
                    for col, _, _, color, _ in METRIC_SPECS
                ),
                key=lambda item: item[0],
            )
            placed_y: list[float] = []
            for y_val, _ in pts:
                y_pos = y_val + 0.032
                if placed_y and y_pos - placed_y[-1] < min_gap:
                    y_pos = placed_y[-1] + min_gap
                placed_y.append(y_pos)
            # If the top label exceeds the upper bound, shift the stack down slightly.
            overflow = placed_y[-1] - 1.05
            if overflow > 0:
                placed_y = [max(0.02, y - overflow) for y in placed_y]
            for (y_val, color), y_pos in zip(pts, placed_y):
                ax.text(
                    x_val,
                    y_pos,
                    f"{y_val:.2f}",
                    ha="center",
                    va="center",
                    fontsize=7.5,
                    color=color,
                )

        xticks = sorted(x_vals.unique().tolist())
        ax.set_title(panel_title, fontsize=12, fontweight="bold")
        ax.set_xlabel("Noise Level (%)", fontsize=10)
        ax.set_xticks(xticks)
        ax.set_xticklabels([f"{int(round(x))}%" for x in xticks])
        x_pad = max(3.0, (max(xticks) - min(xticks)) * 0.06) if len(xticks) > 1 else 5.0
        ax.set_xlim(min(xticks) - x_pad, max(xticks) + x_pad)
        ax.set_ylim(0.0, 1.09)
        ax.grid(True, linestyle="--", alpha=0.4)

    ylabel = (
        "Mean Score ± SD across seeds (0–1)"
        if total_seeds > 1
        else "Mean Score (0–1, single seed)"
    )
    axes[0].set_ylabel(ylabel, fontsize=10)
    axes[1].legend(loc="lower left", frameon=True)

    meta_parts = []
    if n_texts:
        meta_parts.append(f"{n_texts} text{'s' if n_texts != 1 else ''}")
    meta_parts.append(f"{total_seeds} seed{'s' if total_seeds != 1 else ''}")
    meta_str = ", ".join(meta_parts)

    fig.suptitle(
        f"Translation Loop Evaluation — Noise Impact ({title_label}; {meta_str})",
        fontsize=13,
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    print(f"Saved {out_path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plot translation noise impact curves (mean +/- SD across seeds).")
    parser.add_argument("--csv", type=Path, default=Path("results") / "A.csv")
    parser.add_argument("--out", type=Path, default=Path("results") / "noise-A.png")
    parser.add_argument("--label", default="Version A")
    args = parser.parse_args(argv)
    plot_noise_curves(args.csv, args.out, args.label)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
