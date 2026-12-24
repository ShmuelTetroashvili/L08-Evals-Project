# A/B Paired Permutation Test (gemini-4-carbon-medium vs. gemini-4-hydrogen-low)

**H0:** There is no systematic difference between gemini-4-hydrogen-low and gemini-4-carbon-medium (two-sided paired permutation test, mean(gemini-4-hydrogen-low - gemini-4-carbon-medium) = 0, 10,000 random sign flips, seed=0, n=198 paired conditions).

| Metric | n | Mean (gemini-4-carbon-medium) | Mean (gemini-4-hydrogen-low) | Mean Diff (B - A) | Two-sided p-value | Effect Size (mean diff / sd diff) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `judge_score` | 198 | 2.6162 | 2.7020 | +0.0859 | 0.0017 | +0.2296 |
| `accuracy_vs_human` | 40 | 0.7500 | 0.7250 | -0.0250 | 1.0000 | -0.1581 |

Binary `meaning_preserved` agreement between gemini-4-carbon-medium and gemini-4-hydrogen-low: **190/198 (96.0%)**; exact 1–5 `judge_score` match: **172/198 (86.9%)**.

**Conclusion:** We reject H0 at alpha=0.05: gemini-4-hydrogen-low differs significantly from gemini-4-carbon-medium on `judge_score` (mean diff +0.0859, p=0.0017, d=+0.2296).
