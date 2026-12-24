"""Plotting helper for the cosine-similarity threshold sweep (FP vs. FN)."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def plot_threshold_curves(
    sweep: list[dict[str, float | int]],
    rec: dict[str, float | int],
    n_rows: int,
    out_path: Path,
    thresholds: tuple[float, ...],
) -> None:
    df = pd.DataFrame(sweep)
    fig, ax = plt.subplots(figsize=(8.8, 5.1))

    ax.plot(
        df["threshold"], df["FP"], marker="o", linewidth=2.2, markersize=7,
        color="#d62728", label="FP (bad translation wrongly accepted)",
    )
    ax.plot(
        df["threshold"], df["FN"], marker="s", linewidth=2.2, markersize=7,
        color="#1f77b4", label="FN (good translation wrongly rejected)",
    )
    ax.plot(
        df["threshold"], df["errors"], linestyle="--", marker="^", linewidth=1.5,
        markersize=5.5, color="#666666", alpha=0.85, label="Total errors (FP + FN)",
    )

    rec_t = float(rec["threshold"])
    ax.axvline(rec_t, color="#2ca02c", linestyle=":", linewidth=2.0, alpha=0.9)

    y_max = max(int(df["errors"].max()), int(df["FP"].max()), int(df["FN"].max()), 1)
    for _, row in df.iterrows():
        t = float(row["threshold"])
        fp = int(row["FP"])
        fn = int(row["FN"])
        err = int(row["errors"])

        if fp == fn:
            ax.annotate(f"{fp}", (t, fp), textcoords="offset points", xytext=(-7, 8), ha="center", fontsize=8.5, color="#d62728")
            ax.annotate(f"{fn}", (t, fn), textcoords="offset points", xytext=(7, 8), ha="center", fontsize=8.5, color="#1f77b4")
        else:
            # Place red FP label below its marker whenever grey Total Errors sits above it.
            if err > fp:
                fp_xy = (-8, -14) if abs(t - rec_t) < 1e-6 else (0, -14)
            else:
                fp_xy = (0, 8) if fp > fn else (0, -14)

            if fn > fp or (fn == 0 and fp >= 2):
                fn_xy = (-8, 8) if abs(t - rec_t) < 1e-6 else (0, 8)
            else:
                fn_xy = (-8, -14) if abs(t - rec_t) < 1e-6 else (0, -14)

            ax.annotate(f"{fp}", (t, fp), textcoords="offset points", xytext=fp_xy, ha="center", fontsize=8.5, color="#d62728")
            ax.annotate(f"{fn}", (t, fn), textcoords="offset points", xytext=fn_xy, ha="center", fontsize=8.5, color="#1f77b4")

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
    ax.set_xticks(list(thresholds))
    ax.set_xticklabels([f"{t:.2f}" for t in thresholds])
    ax.set_xlim(0.58, 0.97)
    ax.set_ylim(-1.1, y_max + max(2.0, y_max * 0.18))
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, frameon=True)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
