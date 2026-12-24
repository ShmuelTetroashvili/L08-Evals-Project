# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "matplotlib",
#   "pandas",
# ]
# ///
"""Analyze Catch the Fake results, plot debate.png, and print detector & fake-type metrics."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd

DEBATE_DIR = Path(__file__).resolve().parent


def load_turn_details() -> list[dict]:
    records: list[dict] = []
    score_files = sorted(
        list((DEBATE_DIR / "inbox-a").glob("r*-score.json"))
        + list((DEBATE_DIR / "inbox-b").glob("r*-score.json"))
    )
    for sf in score_files:
        data = json.loads(sf.read_text(encoding="utf-8-sig"))
        faker = data["faker"]
        detector = "agent-b" if faker == "agent-a" else "agent-a"
        for d in data.get("details", []):
            records.append(
                {
                    "round": int(data["round"]),
                    "faker": faker,
                    "detector": detector,
                    "type": d["type"],
                    "status": d["status"],
                    "claim_sim": float(d["claim_sim"]),
                    "correction_sim": float(d["correction_sim"]),
                }
            )
    return records


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    sb = pd.read_csv(DEBATE_DIR / "scoreboard.csv", encoding="utf-8-sig")
    details = pd.DataFrame(load_turn_details())

    print("=== PER-AGENT DETECTOR METRICS PER ROUND ===")
    for _, row in sb.iterrows():
        tp = int(row["caught"])
        fn = int(row["missed"]) + int(row["half"])
        fp = int(row["fp"])
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        print(
            f"R{int(row['round'])} | detector={row['detector']} | N={int(row['N'])} | "
            f"TP={tp} FN={fn} FP={fp} | Prec={prec:.2f} Rec={rec:.2f} | Score={row['score']:.1f}"
        )

    print("\n=== BY FAKE TYPE ===")
    by_type = (
        details.groupby("type")
        .agg(
            total=("status", "count"),
            caught=("status", lambda s: int((s == "caught").sum())),
            half=("status", lambda s: int((s == "half").sum())),
            missed=("status", lambda s: int((s == "missed").sum())),
            mean_corr_sim=("correction_sim", "mean"),
            min_corr_sim=("correction_sim", "min"),
        )
        .reset_index()
        .sort_values(["caught", "mean_corr_sim"], ascending=[True, True])
    )
    print(by_type.to_string(index=False))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 5.0))

    # Panel 1: Score per round for each detector
    a_det = sb[sb["detector"] == "agent-a"].sort_values("round")
    b_det = sb[sb["detector"] == "agent-b"].sort_values("round")
    ax1.plot(a_det["round"], a_det["score"], marker="o", linewidth=2.4, markersize=8, label="agent-a (as detector)", color="#1f77b4")
    ax1.plot(b_det["round"], b_det["score"], marker="s", linestyle="--", linewidth=2.4, markersize=8, label="agent-b (as detector)", color="#ff7f0e")
    ax1.set_xticks([1, 2, 3])
    ax1.set_xticklabels(["Round 1\n(N=1 gross)", "Round 2\n(N=3 Slide-7)", "Round 3\n(N=5 subtle)"])
    ax1.set_ylim(0, 11.2)
    ax1.set_ylabel("Turn Score (0–10)")
    ax1.set_title("Detector Score vs. Round Difficulty", fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend(loc="lower left")

    # Panel 2: Mean & min correction_sim by fake type
    bt_sorted = by_type.sort_values("mean_corr_sim", ascending=True)
    y_pos = range(len(bt_sorted))
    ax2.barh(y_pos, bt_sorted["mean_corr_sim"], color="#4c78a8", alpha=0.85, label="Mean correction cosine")
    ax2.scatter(bt_sorted["min_corr_sim"], y_pos, color="#d62728", zorder=5, s=45, label="Min correction cosine")
    ax2.axvline(0.80, color="#2ca02c", linestyle=":", linewidth=2.0, label="Pass threshold (0.80)")
    ax2.set_yticks(list(y_pos))
    ax2.set_yticklabels(bt_sorted["type"])
    ax2.set_xlim(0.70, 1.03)
    ax2.set_xlabel("Correction Cosine Similarity")
    ax2.set_title("Correction Margin by Fake Type (18 Fakes Total)", fontweight="bold")
    ax2.grid(True, axis="x", linestyle="--", alpha=0.4)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, fontsize=8, frameon=True)

    fig.suptitle('"Catch the Fake" — 3 Rounds × 2 Isolated Agents (Ceiling & Margin Analysis)', fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    out_png = DEBATE_DIR / "debate.png"
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"\nSaved {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
