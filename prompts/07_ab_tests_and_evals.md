# 07 — Prompt & Judge A/B Tests and Evaluation Report

*Sessions: Antigravity CLI (`2026-12-22` – `2026-12-23`)*

## Prompt 7.1 (`2026-12-22 22:15`) — Version B Translator Prompts & Run
```text
Create versions\B\translator-fr.md, translator-he.md, translator-en.md
(same language directions as versions\A\).
Each prompt:
ROLE: professional translator X->Y.
TASK: first, silently list every name, number, date and negation in the text;
translate; check that each listed item survived.
FORMAT: output only the final translation, nothing else. Never print the list.

Then run: uv run run_loop.py --version B
```

## Prompt 7.2 (`2026-12-22 22:28`) — Paired Permutation A/B Test #1 (`ab_test.py`)
```text
Write ab_test.py: pair results\A.csv and results\B.csv by (text, noise, level).
H0: version B is not better than version A.
Run a paired permutation test on judge_score (and separately on cosine_sim):
10,000 random sign flips, seed 0, one-sided p-value (B > A).
Report mean A, mean B, mean difference, p, and effect size (mean diff / sd diff).
Write results\ab.md with H0, the table, and ONE conclusion sentence.
Run uv run ab_test.py and show results\ab.md.
```

## Prompt 7.3 (`2026-12-22 22:33`) — Initial Class Summary (`evals.md`)
```text
Write evals.md (Markdown, under one page) from our files:
1. Setup: Antigravity CLI (agy), sub-agents in .agents\agents\, models used, test set, noise grid
2. Results: summary table from results\A.csv and B.csv, plus links to
   results\noise-A.png, results\confusion.md, and results\ab.md
3. One sentence per metric (Levenshtein, cosine, LLM judge): when does it lie?
4. 10/90 audit: total tokens (input/output/thinking) and runtime (seconds) of
   product calls (translators in A) vs testing calls (judge, B version, reruns)
   from the CSV files
5. Limits: only 4 texts, 10 human labels, 1 repeat
6. Next steps for the homework
```

## Prompt 7.4 (`2026-12-23 07:33`) — A/B Test #2 (Judge Model Comparison)
```text
Run A/B test #2 (one change only: judge model gemini-4-hydrogen-low vs gemini-4-carbon-medium
on the exact same translated pairs from runs\log-A.jsonl).
Save results\judge_light.csv and run ab_test.py (paired permutation test, 10,000 sign flips, seed 0)
comparing judge_score (and accuracy vs human labels). Save results\ab2.md with H0, p-value,
effect size, and one conclusion sentence.
```

## Prompt 7.5 (`2026-12-23 07:44`) — Update `evals.md` for Full Scaled-Up Experiment
```text
Update evals.md to cover the full scaled-up experiment:
- Link all graphs and reports: noise-A.png (with SD error bars), confusion.md, threshold.png, ab.md, ab2.md
- Include human inter-rater agreement % from agreement.py
- State and justify our chosen cosine threshold (FP vs FN trade-off)
- Summarize both A/B tests (H0, p-value, effect size)
- Add the 10/90 audit: total tokens and minutes spent on product calls vs testing calls
```

## Version B Prompt Template (`versions/B/translator-{fr,he,en}.md`)
```text
ROLE: professional translator X->Y.
TASK: first, silently list every name, number, date and negation in the text; translate; check that each listed item survived.
FORMAT: output only the final translation, nothing else. Never print the list.
```
