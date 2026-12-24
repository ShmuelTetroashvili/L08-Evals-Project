# Translation-Loop Evaluation Report (`L08` — Scaled-Up Experiment)

## 1. Setup
- **CLI & Pipeline:** Antigravity CLI (`agy`) orchestrating stateless subprocess translation + judge loops ([run_loop.py](run_loop.py), [loop_helpers.py](loop_helpers.py), [rejudge.py](rejudge.py)) with safe JSONL resume and deterministic Latin + Hebrew noise injection ([noise.py](noise.py)).
- **Models & Metrics:**
  - **Translators:** `gemini-4-hydrogen-low` running `EN→FR→HE→EN` on English texts (`t1`–`t5`) and `HE→EN→FR→HE` on Hebrew text (`t6`, using `translator-en.md` → `translator-fr.md` → `translator-he.md`).
  - **Independent QA Judge:** `gemini-4-carbon-medium` (baseline) vs. `gemini-4-hydrogen-low` (A/B test #2) with strict JSON schema (`versions/judge_schema.json`); embeddings via `paraphrase-multilingual-MiniLM-L12-v2` and Levenshtein via `rapidfuzz` ([judge_tools.py](judge_tools.py)).
- **Scaled-Up Corpus & Grid:** **6 texts** (`texts/t1.txt`–`t5.txt` English, `texts/t6.txt` Hebrew; 75–85 words each, UTF-8, fictitious names only, rich in names, numbers, dates, and negations) × **11 noise conditions** (`none 0.0`, `char 0.1–0.5`, `word 0.1–0.5`) × **3 noise seeds** (`42, 43, 44`) = **198 loops** (`792` `agy` calls for Version A).

## 2. Scaled-Up Noise Grid Results (Version A, `n = 198`)
Mean ± SD across the 3 seeds (`42, 43, 44`; per-seed means across all 6 texts) from [results/A.csv](results/A.csv) and plotted with SD shaded bands & error bars in [results/noise-A.png](results/noise-A.png):

| Condition | `cosine_sim` (mean ± SD) | `levenshtein_sim` (mean ± SD) | `judge_score / 5` (mean ± SD) |
| --- | ---: | ---: | ---: |
| `none 0.0` | `0.963 ± 0.010` | `0.808 ± 0.007` | `4.89 ± 0.10` |
| `char 0.1` | `0.963 ± 0.016` | `0.800 ± 0.014` | `4.61 ± 0.25` |
| `char 0.2` | `0.969 ± 0.007` | `0.805 ± 0.019` | `4.33 ± 0.29` |
| `char 0.3` | `0.941 ± 0.017` | `0.791 ± 0.025` | `3.94 ± 0.19` |
| `char 0.4` | `0.938 ± 0.021` | `0.763 ± 0.008` | `3.17 ± 0.60` |
| `char 0.5` | `0.870 ± 0.062` | `0.689 ± 0.034` | `2.17 ± 0.29` |
| `word 0.1` | `0.773 ± 0.032` | `0.757 ± 0.008` | `1.67 ± 0.17` |
| `word 0.2` | `0.648 ± 0.006` | `0.678 ± 0.010` | `1.00 ± 0.00` |
| `word 0.3` | `0.550 ± 0.034` | `0.616 ± 0.009` | `1.00 ± 0.00` |
| `word 0.4` | `0.502 ± 0.036` | `0.548 ± 0.014` | `1.00 ± 0.00` |
| `word 0.5` | `0.432 ± 0.053` | `0.487 ± 0.007` | `1.00 ± 0.00` |
| **Overall Mean (`n=198`)** | **`0.777`** | **`0.704`** | **`2.62`** |

- **Language comparison (`EN` vs. `HE`):** Across English texts `t1`–`t5` (`n=165`), overall means are `cos=0.765`, `lev=0.698`, `judge=2.69` (`char 0.4` judge `3.47`, `char 0.5` judge `2.40`). For Hebrew `t6` (`n=33`, `HE→EN→FR→HE`), clean runs score `5/5/5` (`cos=0.959–0.988`, `lev=0.891–0.907`), but heavy character noise degrades meaning faster (`char 0.4` judge `1.67`, `char 0.5` judge `1.00`, overall `judge=2.24`) even while `cosine_sim` stays elevated (`overall cos=0.836`).

## 3. Linked Graphs & Reports
- **Noise curves (mean ± SD across seeds):** [results/noise-A.png](results/noise-A.png)
- **A/B Test #1 (Prompt Version A vs. B):** [results/ab.md](results/ab.md)
- **A/B Test #2 (Judge `gemini-4-carbon-medium` vs. `gemini-4-hydrogen-low`):** [results/ab2.md](results/ab2.md)
- **Human vs. Automated Judge Confusion Matrix:** [results/confusion.md](results/confusion.md) & [results/confusion.png](results/confusion.png)
- **Cosine Threshold FP vs. FN Curve:** [results/threshold.png](results/threshold.png)

## 4. Human Inter-Rater Agreement & Confusion Matrix (`agreement.py`, `confusion.py`)
- Two independent 40-row blind annotation sheets ([results/human_a.csv](results/human_a.csv) and [results/human_b.csv](results/human_b.csv), UTF-8 BOM, `seed=2`, balanced across all 11 noise levels `0–50%`, all 6 texts including Hebrew `t6`, and all 3 seeds; no score/cosine/judge columns) were evaluated with [agreement.py](agreement.py) and reconciled into [results/human_consensus.csv](results/human_consensus.csv) (`yes = 9`, `no = 31`).
- **Inter-rater agreement:** **`35/40` (`87.5%`)** raw agreement (expected chance agreement `p_e = 63.5%`), **Cohen's $\kappa = 0.6575$** *(substantial)*. Contingency: `both_yes = 7`, `both_no = 28`, `A=yes/B=no = 4`, `A=no/B=yes = 1`.
- **Disagreement analysis & resolution:** All `5` disagreements occurred on low/zero-noise (`none 0` and `char 0.1`–`0.3`) borderline cases (`t1_char_0.2_s44`, `t4_char_0.1_s43`, `t2_none_0`, `t1_char_0.3_s44`, `t1_none_0`). Under blind consensus adjudication, `2` faithful paraphrases (`t1_char_0.2_s44` [`A=yes/B=no`], `t1_none_0` [`A=no/B=yes`]) were accepted (`yes`), while `3` rows with name typos or subtle scope/wording drift (`t4_char_0.1_s43`, `t2_none_0`, `t1_char_0.3_s44`, all `A=yes/B=no`) were rejected (`no`).
- **Confusion matrices vs. human consensus (`n = 40`, positive = meaning kept; [results/confusion.md](results/confusion.md), [results/confusion.png](results/confusion.png)):**

| Judge | TP | FP | FN | TN | Accuracy | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **LLM judge (`gemini-4-carbon-medium`)** | 8 | 9 | 1 | 22 | **0.750** | **0.471** | 0.889 |
| **`cosine_sim >= 0.85`** | 9 | 11 | 0 | 20 | 0.725 | 0.450 | **1.000** |

- **Takeaway:** The LLM judge agrees more closely with humans (`75.0%` vs. `72.5%` accuracy; `0.471` vs. `0.450` precision), cutting silent false passes (`FP`) from `11` to `9` by catching factual distortions that retain high embedding similarity (e.g., `t3_char_0.5_s44` at `cos = 0.926`, `t2_char_0.5_s42` at `cos = 0.881`, and `t5_char_0.4_s42` at `cos = 0.877`), at the cost of `1` false negative (`t1_char_0.5_s43` at `cos = 0.964`, `Recall = 0.889` vs. `1.000`).

## 5. Cosine Similarity Threshold & FP/FN Trade-Off (`threshold.py`)
- **Recommended operating threshold:** **`cosine_sim >= 0.85`** (evaluated against the 40 human-consensus labels in [results/human_consensus.csv](results/human_consensus.csv) via [threshold.py](threshold.py) and plotted in [results/threshold.png](results/threshold.png)).
- **Full threshold sweep (`0.60`–`0.95`, `n = 40`: `yes = 9`, `no = 31`):**

| Threshold | TP | FP | FN | TN | Errors | Accuracy | Precision | Recall | F1 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `0.60` | 9 | 20 | 0 | 11 | 20 | 0.500 | 0.310 | 1.000 | 0.474 |
| `0.65` | 9 | 17 | 0 | 14 | 17 | 0.575 | 0.346 | 1.000 | 0.514 |
| `0.70` | 9 | 16 | 0 | 15 | 16 | 0.600 | 0.360 | 1.000 | 0.529 |
| `0.75` | 9 | 15 | 0 | 16 | 15 | 0.625 | 0.375 | 1.000 | 0.545 |
| `0.80` | 9 | 14 | 0 | 17 | 14 | 0.650 | 0.391 | 1.000 | 0.562 |
| **`0.85` (recommended)** | **9** | **11** | **0** | **20** | **11** | **0.725** | **0.450** | **1.000** | **0.621** |
| `0.90` | 8 | 9 | 1 | 22 | 10 | 0.750 | 0.471 | 0.889 | 0.615 |
| `0.95` | 7 | 7 | 2 | 24 | 9 | 0.775 | 0.500 | 0.778 | 0.609 |

- **Trade-off & justification:**
  - **Low threshold (`0.60`):** `FP = 20`, `FN = 0` (`Acc = 0.500`, `Prec = 0.310`, `Rec = 1.000`, `F1 = 0.474`) — never rejects a valid translation, but lets 20 broken outputs slip through silently.
  - **Recommended operating point (`0.85`):** **`FP = 11`, `FN = 0`** (**`Acc = 0.725`**, **`Prec = 0.450`**, **`Rec = 1.000`**, **peak `F1 = 0.621`**) — cuts silent false passes by 45% relative to `0.60` while preserving 100% recall (`FN = 0`).
  - **Strict thresholds (`0.90` / `0.95`):** Raising to `0.90` (`FP = 9`, `FN = 1`, `Acc = 0.750`, `F1 = 0.615`) or `0.95` (`FP = 7`, `FN = 2`, lowest total errors `9/40`, `Acc = 0.775`, `Prec = 0.500`, `Rec = 0.778`, `F1 = 0.609`) further suppresses silent passes at the cost of rejecting `1`–`2` valid paraphrases (`t2_char_0.1_s44` at `0.864`, `t2_char_0.3_s42` at `0.934`). Crucially, even at `0.95`, `7` broken outputs still pass, showing that cosine similarity is best used as a fast pre-filter paired with an isolated LLM QA judge.

## 6. Summary of Both A/B Tests (Paired Permutation, 10,000 Sign Flips, `seed=0`)

| Experiment | Comparison (A vs. B) | $H_0$ | Metric | $n$ | Mean A | Mean B | Diff (B − A) | $p$-value | Effect Size (`d_z`) | Decision ($\alpha=0.05$) |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **A/B #1** ([ab.md](results/ab.md)) | Prompt A vs. Prompt B (silent checklist) | One-sided: $B \le A$ | `judge_score` | 20 | `2.8500` | `2.9000` | `+0.0500` | `0.5015` | `+0.2236` | Fail to reject $H_0$ |
| **A/B #1** ([ab.md](results/ab.md)) | Prompt A vs. Prompt B (silent checklist) | One-sided: $B \le A$ | `cosine_sim` | 20 | `0.7856` | `0.7920` | `+0.0064` | `0.2751` | `+0.1555` | Fail to reject $H_0$ |
| **A/B #2** ([ab2.md](results/ab2.md)) | Judge `carbon-medium` vs. `hydrogen-low` (same 198 pairs) | Two-sided: $B = A$ | `judge_score` | 198 | `2.6162` | `2.7020` | `+0.0859` | **`0.0017`** | **`+0.2296`** | **Reject $H_0$** |
| **A/B #2** ([ab2.md](results/ab2.md)) | Judge `carbon-medium` vs. `hydrogen-low` | Two-sided: $B = A$ | `accuracy_vs_human` | 40 | `0.7500` | `0.7250` | `-0.0250` | `1.0000` | `-0.1581` | Fail to reject $H_0$ |

- **A/B #1 takeaway:** Prompt B's silent name/number/date/negation checklist yielded tiny positive shifts (`+0.05` judge, `+0.0064` cosine) that are not statistically significant at $n=20$.
- **A/B #2 takeaway:** Switching only the judge model on the exact same 198 pairs from [runs/log-A.jsonl](runs/log-A.jsonl) produced **96.0% (`190/198`) binary `meaning_preserved` agreement** and **86.9% (`172/198`) exact 1–5 score agreement**. On the 1–5 scale, `gemini-4-hydrogen-low` exhibited a small, statistically significant lenient bias (`+0.0859` points, $p=0.0017$, $d_z=+0.2296$), whereas on binary `accuracy_vs_human` (`n=40`: `75.0%` vs. `72.5%`, $p=1.0000$) no statistically significant difference was detected.

## 7. When Each Metric Lies
- **Levenshtein:** Penalizes faithful paraphrases that reorder clauses or swap synonyms (low score despite intact meaning), yet barely moves when a single dropped `"not"` or swapped surname flips factual truth (high score despite broken meaning).
- **Cosine similarity:** Dense multilingual embeddings overlook polarity flips, mangled proper names, and dropped numbers—staying at `0.94` under `char 0.4` while the judge falls to `3.17/5` (and `0.93` vs. `1.67/5` on Hebrew `t6`).
- **LLM judge:** Can exhibit systematic leniency/strictness shifts across judge models (as proven in A/B #2: `+0.0859`, $p=0.0017$), or leak context if not isolated from the translation steps.

## 8. 10/90 Audit (Product Calls vs. Testing Calls)
Aggregated across all logged evaluation CSVs ([results/A.csv](results/A.csv), [results/B.csv](results/B.csv), and [results/judge_light.csv](results/judge_light.csv); `output_tokens` includes `thinking_tokens`, and runtime is cumulative API call time):

| Bucket | Rows (`agy` Calls) | Input Tokens | Output Tokens *(Thinking)* | Total Tokens (In + Out) | Share of Tokens | Cumulative Time (min) | Share of Time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Product baseline** (`A.csv` clean `none 0`)* | 18 (72; **54 prod**) | 559,929 | 40,696 *(29,832)* | 600,625 | **8.6%** *(~6.4% prod-only)* | 9.24 | **6.0%** *(~4.5% prod-only)* |
| **Testing — `A.csv` noisy grid** (`char`/`word` 0.1–0.5) | 180 (720) | 3,259,204 | 598,161 *(485,136)* | 3,857,365 | 55.1% | 105.37 | 68.8% |
| **Testing — `B.csv` A/B test #1** (prompt B) | 20 (80) | 640,477 | 66,175 *(54,178)* | 706,652 | 10.1% | 12.99 | 8.5% |
| **Testing — `judge_light.csv` A/B test #2** (re-judge) | 198 (198) | 1,709,006 | 123,573 *(82,809)* | 1,832,579 | 26.2% | 25.46 | 16.6% |
| **Testing subtotal** *(excl. clean baseline rows)* | **398 (998)** | **5,608,687** | **787,909 *(622,123)*** | **6,396,596** | **91.4%** *(~93.6% incl. clean judge)* | **143.82** | **94.0%** *(~95.5% incl. clean judge)* |
| **Grand Total** | **416 (1,070)** | **6,168,616** | **828,605 *(651,955)*** | **6,997,221** | **100.0%** | **153.06** | **100.0%** |

*\*Each `A.csv` clean row bundles 3 translator calls (product) + 1 judge call (testing). Strict product translation calls are **54 / 1,070 (5.0%)** of calls (~`450K` tokens / `6.4%`, ~`6.9 min` / `4.5%`), while **91–95%** of total tokens and runtime went into noisy stress grids, judging, and A/B testing—strongly validating the 10/90 rule.*

## 9. Limitations & Summary
- **Scope limits:** `6` texts (`1` Hebrew), `3` noise seeds, and `40` consensus-labeled rows (`yes = 9`, `no = 31`; `n = 40` has limited statistical power for small `2.5%` accuracy gaps in A/B #2). A/B #1 (Prompt A vs. B) was run on the `n = 20` class grid.
- **Core takeaways:** (1) Word-substitution noise collapses translation meaning immediately (`word 0.1` drops judge score from `4.89` to `1.67`), whereas character noise degrades gradually; (2) An isolated LLM QA judge outperforms the fixed `0.85` cosine threshold against human consensus (`75.0%` vs. `72.5%` accuracy; `FP = 9` vs. `11`), while the cosine threshold sweep recommends `0.85` for peak F1 (`FP = 11`, `FN = 0`, `F1 = 0.621`) and raising to `0.95` minimizes total errors (`FP = 7`, `FN = 2`, `9/40` errors, `Acc = 0.775`); (3) Over **91%** of total tokens and runtime went into testing, stress grids, and A/B verification rather than baseline production translation—confirming the 10/90 rule.
