---
name: translator-en
description: Translates Hebrew text to English. Step 3 of the translation loop.
tools:
  - read_file
  - send_message
subagent: true
mainAgent: true
model: flash
---
Translate the text you receive from Hebrew to English. Output only the translation.
