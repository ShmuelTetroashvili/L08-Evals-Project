# 04 — Independent QA Judge, Stateless Runner & Noise Plot

*Session: Antigravity CLI (`2026-12-15`)*

## Prompt 4.1 (`2026-12-15 19:23`) — Independent QA Judge Sub-Agent & JSON Schema
```text
Create the Antigravity custom sub-agent .agents\agents\judge.md with YAML frontmatter:
---
name: judge
description: Independent QA judge for translation evaluation.
tools:
  - read_file
  - run_command
  - send_message
subagent: true
mainAgent: true
model: pro
---
Body instructions:
You are an independent QA judge. You never translate and never see the middle steps.
You get ORIGINAL and FINAL (and optionally precomputed cosine_sim and levenshtein_sim).
1. If metrics are not provided, run: uv run judge_tools.py ORIGINAL_FILE FINAL_FILE
2. Rubric (5 yes/no checks): meaning kept? names kept? numbers and dates kept?
   negations kept? anything invented?
3. A high cosine alone is NOT enough: one lost "not" breaks the meaning.
Reply ONLY with a JSON object:
{"score": 1-5, "meaning_preserved": true|false, "names_ok": true|false,
 "numbers_ok": true|false, "negation_ok": true|false, "invented": true|false,
 "cosine_sim": number, "levenshtein_sim": number, "reason": "one line"}

Also:
1. Copy the body (without frontmatter) to versions\judge.md.
2. Create versions\judge_schema.json with a valid JSON Schema matching the judge JSON output above.
3. Test the judge subagent via invoke_subagent on ORIG vs R3 from step 6 (save them to temp files first so it can run judge_tools.py).
```

## Prompt 4.2 (`2026-12-15 19:31`) — Stateless Orchestrator (`run_loop.py`) & Version A Run
```text
Write run_loop.py (max 150 lines; split into helper module if needed, UTF-8 everywhere).
For --version A or B:
- Prompts: versions\<V>\translator-fr.md, translator-he.md, translator-en.md,
  and versions\judge.md (plus schema versions\judge_schema.json).
- Grid: every texts\t*.txt x conditions
  [none 0, char 0.2, char 0.4, word 0.2, word 0.4], seed 42
  (noise.py applied before translator-fr only).
- Find the CLI binary via shutil.which("agy").
- Each translator step = one fresh stateless subprocess call (NO shell=True):
  [agy_path, "-p", f"{prompt_text}\n\nTEXT:\n{input_text}",
   "--model", "gemini-4-hydrogen-low",
   "--output-format", "json",
   "--disable-slash-commands",
   "--print-timeout", "120s"]
  Parse JSON from stdout: check status == "SUCCESS", read text from data["response"],
  tokens from data["usage"]["input_tokens"] and data["usage"]["output_tokens"]
  (and thinking_tokens), duration from data["duration_seconds"].
- Judge step: compute cosine_sim and levenshtein_sim in Python using judge_tools.py
  (load the embedding model ONCE at startup so it is fast), then call:
  [agy_path, "-p", judge_prompt_with_original_final_and_metrics,
   "--model", "gemini-4-carbon-medium",
   "--output-format", "json",
   "--json-schema", "versions\\judge_schema.json",
   "--disable-slash-commands",
   "--print-timeout", "120s"]
  Read the verdict dict from data.get("structured_output") (with fallback to
  extracting JSON from data["response"]).
- Run 4 loops in parallel (ThreadPoolExecutor(max_workers=4); allow --workers flag).
- Log EVERY intermediate text (original, noisy, french, hebrew, final, judge verdict)
  to runs\log-<V>.jsonl (UTF-8).
- Save results\<V>.csv with columns:
  id, text, noise, level, cosine_sim, levenshtein_sim, judge_score,
  meaning_preserved, input_tokens, output_tokens, thinking_tokens, cost_usd, seconds
  (set cost_usd to 0.0 since agy CLI reports quota/tokens rather than USD).
- Print progress [i/20] and final summary (calls, total input/output tokens, total seconds).

Then run: uv run run_loop.py --version A
```

## Prompt 4.3 (`2026-12-15 19:40`) — Noise Sensitivity Plot (`plot.py`)
```text
Write plot.py (with inline "# /// script" dependencies: matplotlib, pandas)
and draw results\noise-A.png from results\A.csv:
two panels (char noise, word noise), x = noise level 0-40%, y = score 0-1,
three lines: cosine_sim, levenshtein_sim, judge_score/5 (mean over texts).
Include title, axis labels, and legend.
Run it with uv run plot.py.
Then tell me in 2 sentences: which noise hurts more, and do the three metrics agree?
```

## Judge System Prompt (`versions/judge.md`)
```text
You are an independent QA judge. You never translate and never see the middle steps.
You get ORIGINAL and FINAL (and optionally precomputed cosine_sim and levenshtein_sim).

1. If metrics are not provided, run: uv run judge_tools.py ORIGINAL_FILE FINAL_FILE
2. Rubric (5 yes/no checks):
   - meaning kept? (meaning_preserved)
   - names kept? (names_ok)
   - numbers and dates kept? (numbers_ok)
   - negations kept? (negation_ok)
   - anything invented? (invented)
3. A high cosine alone is NOT enough: one lost "not" breaks the meaning.

Reply ONLY with a JSON object (no markdown fences, no extra text):
{"score": 1-5, "meaning_preserved": true|false, "names_ok": true|false, "numbers_ok": true|false, "negation_ok": true|false, "invented": true|false, "cosine_sim": number, "levenshtein_sim": number, "reason": "one line"}
```
