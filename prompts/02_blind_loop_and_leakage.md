# 02 — Blind Translation Loop & Context Leakage Comparison

*Session: Antigravity CLI (`2026-12-15`)*

## Prompt 2.1 (`2026-12-15 18:57`) — First Blind Translation Loop (`t1.txt`)
```text
Run the translation loop on texts\t1.txt using invoke_subagent:
1. Give texts\t1.txt content to subagent translator-fr
2. Give ONLY its French output to subagent translator-he
3. Give ONLY the Hebrew output to subagent translator-en
Never show the original English text to translator-he or translator-en.
Save runs\t1-loop.md (UTF-8) with 4 sections:
original, French, Hebrew, final English (blind).
```

## Prompt 2.2 (`2026-12-15 19:08`) — Context Leakage Comparison (Same Session)
```text
Now translate the Hebrew version back to English YOURSELF,
in this same session. Append it to runs\t1-loop.md as
"final English (same session)". Then list every
difference between the two finals and the original.
```

## Output Artifact
- `runs/t1-loop.md` — records the original text, French and Hebrew intermediates, the isolated blind round-trip translation, the same-session (leaked-context) translation, and a difference audit demonstrating why sub-agent isolation is required.
