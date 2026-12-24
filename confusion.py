# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "matplotlib",
#   "pandas",
# ]
# ///
"""Compute confusion matrices comparing LLM judge and cosine>=0.85 against human_kept."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt

from confusion_io import COSINE_THRESHOLD, compute_metrics, load_and_merge, write_markdown


def plot_confusions(
    out_png: Path, m_judge: dict[str, float | int], m_cos: dict[str, float | int]
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.6))
    panels = [
        ("LLM Judge (meaning_preserved)", m_judge),
        (f"Cosine Threshold (cosine_sim >= {COSINE_THRESHOLD})", m_cos),
    ]
    for ax, (title, m) in zip(axes, panels):
        grid = [[m["TP"], m["FN"]], [m["FP"], m["TN"]]]
        tags = [["TP", "FN"], ["FP", "TN"]]
        vmax = max(max(row) for row in grid) or 1
        ax.imshow(grid, cmap="Blues", vmin=0, vmax=vmax)
        for r in range(2):
            for c in range(2):
                val = grid[r][c]
                color = "white" if val > vmax * 0.55 else "#111111"
                ax.text(
                    c, r, f"{tags[r][c]}\n{val}",
                    ha="center", va="center", fontsize=13, fontweight="bold", color=color,
                )
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["Pred: Yes", "Pred: No"])
        ax.set_yticks([0, 1])
        ax.set_yticklabels(["Human: Yes", "Human: No"])
        ax.set_title(
            f"{title}\nAcc={m['accuracy']:.2f}  Prec={m['precision']:.2f}  Rec={m['recall']:.2f}",
            fontsize=11,
            fontweight="bold",
        )
    fig.suptitle(
        "Confusion Matrices vs. Human Labels (Positive = Meaning Kept)",
        fontsize=13,
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=180)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Compute confusion matrices vs human_kept.")
    parser.add_argument("--human", type=Path, default=Path("results") / "human_consensus.csv")
    parser.add_argument("--results", type=Path, default=Path("results") / "A.csv")
    parser.add_argument("--out-md", type=Path, default=Path("results") / "confusion.md")
    parser.add_argument("--out-png", type=Path, default=Path("results") / "confusion.png")
    args = parser.parse_args(argv)

    merged = load_and_merge(args.human, args.results)
    m_judge = compute_metrics(merged["y_human"].tolist(), merged["y_judge"].tolist())
    m_cos = compute_metrics(merged["y_human"].tolist(), merged["y_cos"].tolist())

    winner = write_markdown(args.out_md, merged, m_judge, m_cos)
    plot_confusions(args.out_png, m_judge, m_cos)
    print(f"Saved {args.out_md} and {args.out_png}")
    print(f"LLM judge: {m_judge}")
    print(f"Cosine>=0.85: {m_cos}")
    print(winner)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
