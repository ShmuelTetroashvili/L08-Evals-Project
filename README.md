# Lesson 08 — AI Agent Evals: Translation Loop & "Catch the Fake"

Complete class + homework project for **Lesson 08** (*How do we know our agent is good?*), implemented with **Antigravity CLI (`agy`)**, isolated custom sub-agents, deterministic Python tooling (`uv run`), and statistical evaluation.

## Project Overview

- **Complete Prompt Log (all sessions + sub-agent prompts):** [PROMPTS.md](PROMPTS.md)

### Part 1 — Translation-Loop Evaluation (`EN→FR→HE→EN` & `HE→EN→FR→HE`)
- **Full Report:** [evals.md](evals.md)
- **Architecture:** 3 isolated translator sub-agents (`.agents/agents/translator-{fr,he,en}.md`) + independent QA judge sub-agent (`.agents/agents/judge.md`, strict JSON schema `versions/judge_schema.json`) orchestrated as stateless `agy -p` calls in [run_loop.py](run_loop.py).
- **Scaled-Up Grid:** `6` texts (`texts/t1.txt`–`t5.txt` English + `texts/t6.txt` Hebrew) × `11` noise conditions (`none 0`, `char 0.1–0.5`, `word 0.1–0.5`) × `3` seeds (`42, 43, 44`) = **`198` loops** (`792` calls for Version A) + `198` re-judge calls for A/B Test #2.
- **Key Artifacts:**
  - Noise sensitivity plot (`mean ± SD`): [results/noise-A.png](results/noise-A.png)
  - Blind human annotation & inter-rater agreement (`82.5%`, Cohen's $\kappa = 0.5882$): [agreement.py](agreement.py), [results/human_a.csv](results/human_a.csv), [results/human_b.csv](results/human_b.csv), [results/human_consensus.csv](results/human_consensus.csv)
  - Confusion matrices (`LLM judge 82.5%` vs. `cosine >= 0.85` `75.0%`): [confusion.py](confusion.py), [results/confusion.md](results/confusion.md), [results/confusion.png](results/confusion.png)
  - Cosine threshold sweep (`recommended >= 0.95`, `FP=5, FN=1, F1=0.750`): [threshold.py](threshold.py), [results/threshold.png](results/threshold.png)
  - Paired permutation A/B tests (10,000 sign flips, `seed=0`): [results/ab.md](results/ab.md) (Prompt A vs. B) & [results/ab2.md](results/ab2.md) (Judge `gemini-4-carbon-medium` vs. `gemini-4-hydrogen-low`, `p = 0.0017`).

### Part 2 — "Catch the Fake" Adversarial Agent Game (`debate/`)
- **Full Report:** [debate/debate.md](debate/debate.md)
- **Rules & Deterministic Tools:** [debate/RULES.md](debate/RULES.md), [debate/tools/keyhash.py](debate/tools/keyhash.py) (SHA-256 key lock), [debate/tools/score_turn.py](debate/tools/score_turn.py) (cosine scorer reusing [judge_tools.py](judge_tools.py)), [debate/debate_analysis.py](debate/debate_analysis.py).
- **Execution:** 3 escalating rounds (`N = 1, 3, 5`; `6` turns total, `18` planted fakes) between isolated agents `agent-a` and `agent-b` communicating via `inbox-a/` and `inbox-b/`, with `6/6` verified SHA-256 hash matches.
- **Key Artifacts:** [debate/scoreboard.csv](debate/scoreboard.csv), [debate/debate.png](debate/debate.png), [debate/debate.md](debate/debate.md).

## Reproducing the Analysis
```powershell
# Part 1 analysis & plots
uv run plot.py
uv run agreement.py
uv run threshold.py
uv run confusion.py --human results\human_consensus.csv
uv run ab_test.py --csv-a results\A.csv --csv-b results\judge_light.csv --label-a "gemini-4-carbon-medium" --label-b "gemini-4-hydrogen-low" --metrics judge_score --human results\human_consensus.csv --two-sided --out results\ab2.md

# Part 2 debate analysis
cd debate
uv run debate_analysis.py
```
