# 03 — Deterministic Noise Injector & Similarity Metrics

*Session: Antigravity CLI (`2026-12-15`)*

## Prompt 3.1 (`2026-12-15 19:14`) — Deterministic Noise Injector (`noise.py`)
```text
Write noise.py (max 150 lines, Python standard library only, UTF-8 everywhere):
- char_noise(text, level, seed): for a fraction `level` of the letters,
  randomly choose to replace with a keyboard neighbour, delete, or swap
  with the next letter.
- word_noise(text, level, seed): replace a fraction `level` of the words
  with random unrelated English words (e.g. banana, spaceship, violin...).
- Same seed -> exact same output. Keep punctuation.
- CLI: uv run noise.py FILE --type char|word --level 0.2 --seed 42
Demo on texts\t4.txt: print char 20%, char 40%, word 20%, word 40%.
```

## Prompt 3.2 (`2026-12-15 19:16`) — Semantic & Character Metrics (`judge_tools.py`)
```text
Write judge_tools.py (max 150 lines, UTF-8). Put its dependencies in an
inline "# /// script" block (sentence-transformers, rapidfuzz) so
"uv run" works cleanly.
- levenshtein_sim(a, b): 1 - distance / max(len(a), len(b))
- cosine_sim(a, b): embeddings from paraphrase-multilingual-MiniLM-L12-v2,
  normalized, dot product. cosine_dist = 1 - cosine_sim.
- CLI: uv run judge_tools.py FILE_A FILE_B
  -> prints JSON {levenshtein_sim, cosine_sim, cosine_dist}
Test it on these pairs and print a table:
ORIG = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
R1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
R3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."
```

## Output Artifacts
- `noise.py` (with `noise_data.py` after the modular refactor)
- `judge_tools.py` — deterministic Levenshtein and MiniLM cosine metrics plus Slide 22 paradox verification
