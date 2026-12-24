"""Statistical aggregation and non-overlapping label placement for noise-impact plots."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

METRIC_SPECS: tuple[tuple[str, str, str, str], ...] = (
    ("cosine_sim", "cosine_sim", "o", "#1f77b4"),
    ("levenshtein_sim", "levenshtein_sim", "s", "#ff7f0e"),
    ("judge_norm", "judge_score / 5", "^", "#2ca02c"),
)
METRIC_COLS = [m[0] for m in METRIC_SPECS]


def load_results_df(csv_path: Path) -> tuple[pd.DataFrame, int, int]:
    """Load results CSV and return (df, n_texts, total_seeds)."""
    df = pd.read_csv(csv_path, encoding="utf-8")
    df["judge_norm"] = df["judge_score"] / 5.0
    df["level_pct"] = (df["level"].astype(float) * 100.0).round(4)
    n_texts = int(df["text"].nunique()) if "text" in df.columns else 0
    has_seed = "seed" in df.columns and not df["seed"].isna().all()
    total_seeds = int(df["seed"].nunique()) if has_seed else 1
    return df, n_texts, total_seeds


def aggregate_by_seed(sub: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Compute per-level mean and SD across seeds (averaging across texts per seed first)."""
    work = sub.copy()
    if "seed" not in work.columns or work["seed"].isna().all():
        work["seed"] = 0

    n_seeds = int(work["seed"].nunique())
    per_seed = work.groupby(["level_pct", "seed"], as_index=False)[METRIC_COLS].mean()
    grouped = per_seed.groupby("level_pct", as_index=False)[METRIC_COLS].agg(["mean", "std"])
    grouped.columns = [
        "level_pct" if col[0] == "level_pct" else f"{col[0]}_{col[1]}"
        for col in grouped.columns
    ]
    for col in METRIC_COLS:
        grouped[f"{col}_std"] = grouped[f"{col}_std"].fillna(0.0)
    return grouped.sort_values("level_pct").reset_index(drop=True), n_seeds


def _place_row_labels(
    x_val: float, pts: list[tuple[float, float, str]]
) -> list[tuple[float, float, str, str]]:
    """Return non-overlapping (x, y, text, color) tuples for one noise level.

    pts is sorted ascending by mean: [bot, mid, top], each as (mean, sd, color).
    """
    bot, mid, top = pts[0], pts[1], pts[2]
    top_y, top_sd, top_c = top
    mid_y, mid_sd, mid_c = mid
    bot_y, bot_sd, bot_c = bot

    pad = 0.036
    min_gap = 0.062

    # Highest metric always goes cleanly above its upper error bar.
    y_top = min(1.06, top_y + max(top_sd, 0.012) + pad)

    gap_top_mid = top_y - mid_y
    gap_mid_bot = mid_y - bot_y

    # Middle metric: put on the side with more clearance from its neighbors.
    if gap_top_mid <= gap_mid_bot:
        # Close to top (e.g. 0%, char 10%, word 10%-50%): place below mid.
        y_mid = mid_y - max(mid_sd, 0.012) - pad
        x_mid = x_val
    else:
        # Close to bot (e.g. char 20%, char 30%) or well separated (char 40%, 50%): place above mid.
        y_mid = mid_y + max(mid_sd, 0.012) + pad
        x_mid = x_val
        if top_y - top_sd - y_mid < 0.035:
            # Tight squeeze between top and mid (e.g. char 20%): keep near mid, shift right.
            y_mid = mid_y + 0.030
            x_mid = x_val + 2.8

    # Lowest metric: place above when isolated near bottom (e.g. word 20%-50%), else below.
    if bot_y <= 0.36 and gap_mid_bot >= 0.20:
        y_bot = bot_y + max(bot_sd, 0.012) + pad
    else:
        y_bot = max(0.03, bot_y - max(bot_sd, 0.012) - pad)

    # Final vertical de-confliction for labels sharing the same x column.
    if abs(x_mid - x_val) < 0.5 and abs(y_mid - y_bot) < min_gap:
        if y_mid >= y_bot:
            y_bot = max(0.03, y_mid - min_gap)
        else:
            y_mid = y_bot + min_gap
    if abs(x_mid - x_val) < 0.5 and abs(y_top - y_mid) < min_gap:
        y_top = min(1.06, y_mid + min_gap)

    return [
        (x_val, y_bot, f"{bot_y:.2f}", bot_c),
        (x_mid, y_mid, f"{mid_y:.2f}", mid_c),
        (x_val, y_top, f"{top_y:.2f}", top_c),
    ]


def compute_label_positions(grouped: pd.DataFrame) -> list[tuple[float, float, str, str]]:
    """Compute non-overlapping label positions for every noise level in a panel."""
    labels: list[tuple[float, float, str, str]] = []
    for row_idx in range(len(grouped)):
        x_val = float(grouped.loc[row_idx, "level_pct"])
        pts = sorted(
            (
                (
                    float(grouped.loc[row_idx, f"{col}_mean"]),
                    float(grouped.loc[row_idx, f"{col}_std"]),
                    color,
                )
                for col, _, _, color in METRIC_SPECS
            ),
            key=lambda item: item[0],
        )
        labels.extend(_place_row_labels(x_val, pts))
    return labels
