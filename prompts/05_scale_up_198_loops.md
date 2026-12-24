# 05 — Scaled-Up 198-Loop Experiment (EN + HE, 11 Conditions, 3 Seeds)

*Session: Antigravity CLI (`2026-12-22` – `2026-12-23`)*

## Prompt 5.1 (`2026-12-22 23:16`) — Expand Corpus (`t5`, `t6` Hebrew) & Upgrade Runner / Plot
```text
Prepare the scaled-up experiment in this L08 folder, reusing our existing agy-based scripts:
1. Add two new test texts (60-100 words each, UTF-8, fictitious names only):
   - texts\t5.txt (English, with names, numbers, dates, and negation)
   - texts\t6.txt (Hebrew, with names, numbers, dates, and negation)
2. Update run_loop.py:
   - Detect Hebrew texts (like t6.txt): for Hebrew, run the loop HE -> EN -> FR -> HE
     (using versions\<V>\translator-en.md, translator-fr.md, translator-he.md in that order).
   - Support noise levels: none 0, plus char [0.1, 0.2, 0.3, 0.4, 0.5] and word [0.1, 0.2, 0.3, 0.4, 0.5]
     (11 conditions total).
   - Support --seeds 42,43,44 and --only-text (e.g., --only-text t1) for a small pilot run first.
   - Support --judge-model so we can test a different judge model in A/B test #2.
   - Safe resume: if runs\log-<V>.jsonl already has a completed (text, noise, level, seed), skip it
     and append only missing runs.
3. Update plot.py to plot mean +/- SD (error bars or shaded band across seeds) per noise level.
Do NOT run the full 198-loop grid yet.
```

## Prompt 5.2 (`2026-12-22 23:30`) — Pilot Run on `t1`
```text
uv run run_loop.py --version A --seeds 42,43,44 --only-text t1
```

## Prompt 5.3 (`2026-12-22 23:39`) — Full 198-Loop Grid & Updated Plot
```text
uv run run_loop.py --version A --seeds 42,43,44
uv run plot.py
```

## Prompt 5.4 (`2026-12-23 07:00`) — Resume Remaining Loops
```text
resume
```

## Output Artifacts
- `texts/t5.txt` (English) and `texts/t6.txt` (Hebrew, triggering `HE -> EN -> FR -> HE`)
- `runs/log-A.jsonl` and `results/A.csv` (198 completed loops = 6 texts x 11 conditions x 3 seeds)
- `results/noise-A.png` (mean +/- SD curves across seeds)
