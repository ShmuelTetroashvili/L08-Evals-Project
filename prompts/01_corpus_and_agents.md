# 01 — Test Corpus & Translator Sub-Agents (Version A)

*Session: Antigravity CLI (`2026-12-15`)*

## Prompt 1.1 (`2026-12-15 18:55`) — Create 4-Text Psychology Test Corpus
```text
Create a small test set for a translation evaluation.
Our field is: PSYCHOLOGY
Write 4 short English texts, 60-100 words each, into
texts\t1.txt .. texts\t4.txt (UTF-8):
t1 - an academic abstract
t2 - a short news item
t3 - an idiom-rich, informal paragraph
t4 - a factual text with at least 2 person names,
     2 numbers, 1 date and 1 negation ("did not", "never")
Use fictitious names only. No real private data.
Then print a table: file, genre, word count, and the
names/numbers/negations each text contains.
```

## Prompt 1.2 (`2026-12-15 18:57`) — Create 3 Translator Sub-Agents (Version A)
```text
Create three Antigravity custom sub-agents in .agents\agents\:
- translator-fr.md : English -> French
- translator-he.md : French -> Hebrew
- translator-en.md : Hebrew -> English

Each file must use valid Antigravity YAML frontmatter:
---
name: translator-XX
description: Translates X text to Y. Step N of the translation loop.
tools:
  - read_file
  - send_message
subagent: true
mainAgent: true
model: flash
---
Body = ONE line only (version A):
"Translate the text you receive from X to Y. Output only the translation."

Also copy the three bodies (body only, without YAML frontmatter) into
versions\A\ with the same file names so a script can reuse them.
Show me the three files.
```

## Resulting Version A Prompt Bodies (`versions/A/`)
- `translator-fr.md`: `Translate the text you receive from English to French. Output only the translation.`
- `translator-he.md`: `Translate the text you receive from French to Hebrew. Output only the translation.`
- `translator-en.md`: `Translate the text you receive from Hebrew to English. Output only the translation.`
