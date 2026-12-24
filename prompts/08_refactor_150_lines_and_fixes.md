# 08 — Codebase Refactoring (≤150 Lines), Reproducibility Fixes, Self-Tests & Plot Polish

*Session: Antigravity CLI (`2026-12-23` – `2026-12-24`; commits `55222f7` and `390ed7e`)*

## Refactoring & Hardening Prompt
```text
Audit and harden the entire L08 repository before final submission:
1. Enforce LF line endings across text/code/JSON files via .gitattributes so
   SHA-256 key commitments in debate\ are reproducible across Windows and POSIX.
2. Refactor every Python file across the repo (root and debate\) to be <= 150 lines
   by splitting oversized scripts into clean helper modules without changing CLI behavior.
3. Fix reproducibility issues in agreement.py and ab_test.py:
   - agreement.py must not silently overwrite an already-resolved results\human_consensus.csv
     unless --overwrite is explicitly passed, and must emit LF line endings.
   - ab_test.py must support --allow-subset when pairing a full run (results\A.csv, 198 rows)
     against a smaller grid (results\B.csv, 20 rows) on shared keys.
4. Add deterministic self-tests:
   - Add --selftest to judge_tools.py to reproduce the Slide 22 paradox table (ORIG vs R1/R3).
   - Add debate\tools\selftest_score.py verifying caught=1, half=1, missed=1, fp=1 (score=4.0)
     and writing debate\tools\selftest_output.txt.
5. Fix all chart label/legend overlaps and regenerate results\noise-A.png,
   results\threshold.png, and debate\debate.png.
```

## Summary of Implemented Changes

### 1. Cross-Platform LF Enforcement (`.gitattributes`, commit `55222f7`)
- Added `.gitattributes` enforcing `text eol=lf` for `*.json`, `*.txt`, `*.csv`, `*.py`, and `*.md` so SHA-256 hashes computed by `debate/tools/keyhash.py` never drift due to CRLF/LF conversion.

### 2. Modular Split — Every `.py` File ≤ 150 Lines (commit `390ed7e`)
| Original Script | Refactored Modules (Line Counts) |
| :--- | :--- |
| `run_loop.py` + `loop_helpers.py` | `run_loop.py` (150), `agy_runner.py` (102), `loop_io.py` (144), `loop_worker.py` (135) |
| `ab_test.py` | `ab_test.py` (94), `ab_stats.py` (124), `ab_report.py` (81) |
| `confusion.py` | `confusion.py` (86), `confusion_io.py` (112) |
| `noise.py` | `noise.py` (131), `noise_data.py` (54) |
| `plot.py` | `plot.py` (110), `plot_stats.py` (120) |
| `threshold.py` | `threshold.py` (134), `threshold_plot.py` (89) |
| `label_tool.py` | `label_tool.py` (126) + extracted `label_ui.html` |
| Other scripts (verified ≤ 150) | `agreement.py` (145), `judge_tools.py` (113), `rejudge.py` (109), `debate/debate_analysis.py` (121), `debate/tools/keyhash.py` (37), `debate/tools/score_turn.py` (131), `debate/tools/selftest_score.py` (77) |

### 3. Reproducibility Fixes (`agreement.py`, `ab_test.py`)
- **`agreement.py`:** Added `is_resolved_consensus()` so re-running `uv run agreement.py` preserves an already-resolved `results/human_consensus.csv` unless `--overwrite` is passed; standardized `lineterminator="\n"`.
- **`ab_test.py`:** Added `--allow-subset` to pair shared `(text, noise, level, seed)` keys cleanly when comparing the 198-row `results/A.csv` against the 20-row `results/B.csv`, keeping strict full-set matching as the default.

### 4. Deterministic Self-Tests
- **`judge_tools.py --selftest`:** Runs the Slide 22 paradox comparison (`ORIG` vs `R1` and `ORIG` vs `R3`) directly from the CLI.
- **`debate/tools/selftest_score.py`:** Verifies all four scoring outcomes (`caught=1, half=1, missed=1, fp=1`, `score=4.0`) against `debate/tools/score_turn.py` and writes `debate/tools/selftest_output.txt`.

### 5. Chart Overlap Fixes
- **`results/noise-A.png` (`plot.py`, `plot_stats.py`):** Added `compute_label_positions()` / `_place_row_labels()` with vertical/horizontal de-confliction, translucent white label boxes, and expanded y-limit (`1.11`) so numeric annotations never collide with error bars or curves.
- **`results/threshold.png` (`threshold_plot.py`):** Adjusted `FP`/`FN` annotation offsets relative to the `Total errors` curve and recommended-threshold vertical line, and placed the legend cleanly below the x-axis.
- **`debate/debate.png` (`debate/debate_analysis.py`):** Moved the Panel 2 legend below the axis (`bbox_to_anchor=(0.5, -0.18)`) with padded figure margins (`rect=(0, 0.04, 1, 0.94)`).
