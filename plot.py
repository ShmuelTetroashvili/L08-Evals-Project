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

from plot_stats import METRIC_SPECS, aggregate_by_seed, compute_label_positions, load_results_df


def _plot_panel(ax: plt.Axes, sub: pd.DataFrame, panel_title: str) -> None:
    if sub.empty:
        ax.set_title(f"{panel_title} (no data)", fontsize=12, fontweight="bold")
        return

    grouped, panel_seeds = aggregate_by_seed(sub)
    x_vals = grouped["level_pct"]

    for col, label, marker, color in METRIC_SPECS:
        means = grouped[f"{col}_mean"]
        sds = grouped[f"{col}_std"]
        lower = (means - sds).clip(lower=0.0, upper=1.0)
        upper = (means + sds).clip(lower=0.0, upper=1.0)

        ax.fill_between(x_vals, lower, upper, color=color, alpha=0.14, linewidth=0)
        if panel_seeds > 1:
            ax.errorbar(
                x_vals, means, yerr=sds, fmt=f"-{marker}", linewidth=2.0,
                markersize=6.5, capsize=3.5, elinewidth=1.2, color=color, label=label,
            )
        else:
            ax.plot(
                x_vals, means, marker=marker, linewidth=2.0,
                markersize=6.5, color=color, label=label,
            )

    bbox_style = {"facecolor": "white", "alpha": 0.72, "edgecolor": "none", "pad": 0.5}
    for x_pos, y_pos, text, color in compute_label_positions(grouped):
        ax.text(
            x_pos, y_pos, text, ha="center", va="center",
            fontsize=7.5, color=color, bbox=bbox_style, zorder=6,
        )

    xticks = sorted(x_vals.unique().tolist())
    ax.set_title(panel_title, fontsize=12, fontweight="bold")
    ax.set_xlabel("Noise Level (%)", fontsize=10)
    ax.set_xticks(xticks)
    ax.set_xticklabels([f"{int(round(x))}%" for x in xticks])
    x_pad = max(3.5, (max(xticks) - min(xticks)) * 0.08) if len(xticks) > 1 else 5.0
    ax.set_xlim(min(xticks) - x_pad, max(xticks) + x_pad)
    ax.set_ylim(0.0, 1.11)
    ax.grid(True, linestyle="--", alpha=0.4)


def plot_noise_curves(csv_path: Path, out_path: Path, title_label: str) -> None:
    df, n_texts, total_seeds = load_results_df(csv_path)
    baseline = df[df["noise"] == "none"]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.2), sharey=True)

    for ax, (noise_type, title) in zip(axes, [("char", "Character Noise"), ("word", "Word Noise")]):
        sub = pd.concat([baseline, df[df["noise"] == noise_type]], ignore_index=True)
        _plot_panel(ax, sub, title)

    ylabel = (
        "Mean Score ± SD across seeds (0–1)"
        if total_seeds > 1
        else "Mean Score (0–1, single seed)"
    )
    axes[0].set_ylabel(ylabel, fontsize=10)
    axes[1].legend(loc="lower left", frameon=True)

    meta = [f"{n_texts} text{'s' if n_texts != 1 else ''}"] if n_texts else []
    meta.append(f"{total_seeds} seed{'s' if total_seeds != 1 else ''}")
    fig.suptitle(
        f"Translation Loop Evaluation — Noise Impact ({title_label}; {', '.join(meta)})",
        fontsize=13,
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    print(f"Saved {out_path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Plot translation noise impact curves (mean +/- SD across seeds)."
    )
    parser.add_argument("--csv", type=Path, default=Path("results") / "A.csv")
    parser.add_argument("--out", type=Path, default=Path("results") / "noise-A.png")
    parser.add_argument("--label", default="Version A")
    args = parser.parse_args(argv)
    plot_noise_curves(args.csv, args.out, args.label)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
