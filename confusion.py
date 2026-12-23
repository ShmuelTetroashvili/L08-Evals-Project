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
import pandas as pd

COSINE_THRESHOLD = 0.85


def parse_bool(val: object, field: str, row_id: str) -> bool:
    if pd.isna(val):
        raise ValueError(f"Empty '{field}' value for row '{row_id}'.")
    text = str(val).strip().lower()
    if text in {"yes", "y", "true", "1"}:
        return True
    if text in {"no", "n", "false", "0"}:
        return False
    raise ValueError(
        f"Invalid '{field}' value {val!r} for row '{row_id}' (expected yes/no)."
    )


def compute_metrics(y_true: list[bool], y_pred: list[bool]) -> dict[str, float | int]:
    tp = sum(t and p for t, p in zip(y_true, y_pred))
    fp = sum((not t) and p for t, p in zip(y_true, y_pred))
    fn = sum(t and (not p) for t, p in zip(y_true, y_pred))
    tn = sum((not t) and (not p) for t, p in zip(y_true, y_pred))
    total = tp + fp + fn + tn
    acc = (tp + tn) / total if total else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    return {
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
    }


def write_markdown(
    out_md: Path,
    merged: pd.DataFrame,
    m_judge: dict[str, float | int],
    m_cos: dict[str, float | int],
) -> str:
    if m_judge["accuracy"] > m_cos["accuracy"]:
        winner = "LLM judge (`meaning_preserved`) agrees more with humans."
    elif m_cos["accuracy"] > m_judge["accuracy"]:
        winner = f"`cosine_sim >= {COSINE_THRESHOLD}` agrees more with humans."
    else:
        winner = "Both judges tie on accuracy against human labels."

    def _matrix_md(name: str, m: dict[str, float | int]) -> str:
        return (
            f"### {name}\n\n"
            f"| | Pred: Yes | Pred: No |\n"
            f"| --- | ---: | ---: |\n"
            f"| **Human: Yes** | TP = {m['TP']} | FN = {m['FN']} |\n"
            f"| **Human: No** | FP = {m['FP']} | TN = {m['TN']} |\n\n"
            f"- Accuracy: **{m['accuracy']:.3f}** | "
            f"Precision: **{m['precision']:.3f}** | "
            f"Recall: **{m['recall']:.3f}**\n"
        )

    lines = [
        "# Confusion Matrix Evaluation (Human vs. Automated Judges)\n",
        "Positive class = meaning kept (`yes`).\n",
        "## Summary Metrics\n",
        "| Judge | TP | FP | FN | TN | Accuracy | Precision | Recall |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| LLM judge (`meaning_preserved`) | {m_judge['TP']} | {m_judge['FP']} | "
        f"{m_judge['FN']} | {m_judge['TN']} | {m_judge['accuracy']:.3f} | "
        f"{m_judge['precision']:.3f} | {m_judge['recall']:.3f} |",
        f"| `cosine_sim >= {COSINE_THRESHOLD}` | {m_cos['TP']} | {m_cos['FP']} | "
        f"{m_cos['FN']} | {m_cos['TN']} | {m_cos['accuracy']:.3f} | "
        f"{m_cos['precision']:.3f} | {m_cos['recall']:.3f} |\n",
        f"**Conclusion:** {winner}\n",
        _matrix_md("1. LLM Judge (`meaning_preserved`)", m_judge),
        _matrix_md(f"2. Cosine Threshold (`cosine_sim >= {COSINE_THRESHOLD}`)", m_cos),
        "## Per-Row Comparison\n",
        "| id | human_kept | meaning_preserved | cosine_sim | cosine>=0.85 |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for _, row in merged.iterrows():
        lines.append(
            f"| `{row['id']}` | {'yes' if row['y_human'] else 'no'} | "
            f"{'yes' if row['y_judge'] else 'no'} | {row['cosine_sim']:.3f} | "
            f"{'yes' if row['y_cos'] else 'no'} |"
        )

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return winner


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
    fig.suptitle("Confusion Matrices vs. Human Labels (Positive = Meaning Kept)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=180)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Compute confusion matrices vs human_kept.")
    parser.add_argument("--human", type=Path, default=Path("results") / "human.csv")
    parser.add_argument("--results", type=Path, default=Path("results") / "A.csv")
    parser.add_argument("--out-md", type=Path, default=Path("results") / "confusion.md")
    parser.add_argument("--out-png", type=Path, default=Path("results") / "confusion.png")
    args = parser.parse_args(argv)

    human_df = pd.read_csv(args.human, encoding="utf-8-sig")
    res_df = pd.read_csv(args.results, encoding="utf-8")
    merged = human_df.merge(res_df, on="id", how="inner")
    if len(merged) != len(human_df):
        raise ValueError(f"Join mismatch: {len(merged)} matched out of {len(human_df)} human rows.")

    missing = merged[merged["human_kept"].isna() | (merged["human_kept"].astype(str).str.strip() == "")]
    if not missing.empty:
        ids = ", ".join(missing["id"].tolist())
        raise SystemExit(
            f"ERROR: 'human_kept' is empty for {len(missing)} row(s) in {args.human}: {ids}\n"
            f"Please fill 'human_kept' with 'yes' or 'no' in {args.human} and re-run."
        )

    merged["y_human"] = [parse_bool(v, "human_kept", i) for v, i in zip(merged["human_kept"], merged["id"])]
    merged["y_judge"] = [parse_bool(v, "meaning_preserved", i) for v, i in zip(merged["meaning_preserved"], merged["id"])]
    merged["y_cos"] = [float(v) >= COSINE_THRESHOLD for v in merged["cosine_sim"]]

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
