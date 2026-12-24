# A/B Paired Permutation Test (Version A vs. Version B)

**H0:** Version B is not better than Version A (one-sided paired permutation test, Version B > Version A, 10,000 random sign flips, seed=0, n=20 paired conditions).

| Metric | n | Mean (Version A) | Mean (Version B) | Mean Diff (B - A) | One-sided p-value | Effect Size (mean diff / sd diff) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `judge_score` | 20 | 2.8500 | 2.9000 | +0.0500 | 0.5015 | +0.2236 |
| `cosine_sim` | 20 | 0.7856 | 0.7920 | +0.0064 | 0.2751 | +0.1555 |

Binary `meaning_preserved` agreement between Version A and Version B: **20/20 (100.0%)**; exact 1–5 `judge_score` match: **19/20 (95.0%)**.

**Conclusion:** We fail to reject H0 at alpha=0.05: neither `judge_score` (mean diff +0.0500, p=0.5015) nor `cosine_sim` (mean diff +0.0064, p=0.2751) shows a statistically significant improvement for Version B over Version A.
