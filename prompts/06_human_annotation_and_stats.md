# 06 — Blind Human Annotation, Inter-Rater Agreement & Threshold Sweep

*Sessions: Antigravity CLI (`2026-12-22` – `2026-12-23`)*

## Prompt 6.1 (`2026-12-22 22:00`) — Initial 10-Row Blind Human Sheet
```text
Pick 10 rows of results\A.csv (seed 1, mix of noise levels — ensure at least
4 rows come from 40% noise) joined with original and final text from runs\log-A.jsonl.
Write results\human.csv (UTF-8 with BOM so Excel displays cleanly) with columns:
id, original, final, human_kept (leave human_kept empty).
Do NOT include any score, cosine, or judge column.
```

## Prompt 6.2 (`2026-12-22 22:01`) — Confusion Matrix Script (`confusion.py`)
```text
Write confusion.py (with inline "# /// script" deps if needed):
join results\human.csv with results\A.csv by id.
Positive = meaning kept ("yes").
Compute two confusion matrices vs human_kept:
(1) judge meaning_preserved
(2) cosine_sim >= 0.85
For each: TP, FP, FN, TN, accuracy, precision, recall.
Save results\confusion.md and results\confusion.png.
Run it and answer: which judge agrees more with the humans?
```

## Prompt 6.3 (`2026-12-23 07:13`) — Generate 40-Row Blind Human Sheets (`human_a.csv`, `human_b.csv`)
```text
Pick 40 rows from results\A.csv (seed 2, balanced across all noise levels 0-50%)
joined with original and final text from runs\log-A.jsonl.
Save two identical blind sheets (UTF-8 BOM):
- results\human_a.csv (columns: id, original, final, human_kept)
- results\human_b.csv (columns: id, original, final, human_kept)
Do NOT include any score, cosine, or judge columns.
```

## Prompt 6.4 (`2026-12-23 07:25`) — Inter-Rater Agreement (`agreement.py`) & Threshold Sweep (`threshold.py`)
```text
1. Write agreement.py: compare results\human_a.csv and results\human_b.csv by id.
   Print agreement % (and Cohen's kappa), list disagreements, and create results\human_consensus.csv
   (you can mark disagreements for us to resolve, or use human_a where agreed).
2. Write threshold.py: sweep cosine_sim thresholds from 0.60 to 0.95 (step 0.05) against the human
   labels, compute FP and FN at each threshold, plot results\threshold.png (FP vs FN curves),
   and recommend one threshold with a clear trade-off explanation.
Run both scripts and show the outputs.
```

## Local Blind Labeling UI (`label_tool.py` & `label_ui.html`)
To make blind human annotation faster and less error-prone on both English and RTL Hebrew pairs without ever exposing scores, a lightweight local HTTP tool (`label_tool.py` + `label_ui.html`) was created to display side-by-side `original` vs `final` texts with keyboard shortcuts (`Y` / `N`) writing directly back to `results/human.csv`, `results/human_a.csv`, and `results/human_b.csv`.

## Output Artifacts
- `results/human.csv`, `results/human_a.csv`, `results/human_b.csv`, `results/human_consensus.csv`
- `agreement.py`, `confusion.py` (`confusion_io.py`), `threshold.py` (`threshold_plot.py`)
- `results/confusion.md`, `results/confusion.png`, `results/threshold.png`
