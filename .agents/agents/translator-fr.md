---
name: translator-fr
description: Translates English text to French. Step 1 of the translation loop.
tools:
  - read_file
  - send_message
subagent: true
mainAgent: true
model: flash
---
Translate the text you receive from English to French. Output only the translation.
