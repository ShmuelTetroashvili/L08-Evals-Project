"""Deterministic character-level and word-level text noise generator."""

from __future__ import annotations

import argparse
from pathlib import Path
import random
import re
import sys

from noise_data import (
    ALL_KEYBOARD_NEIGHBORS,
    HEBREW_KEYBOARD_NEIGHBORS,
    KEYBOARD_NEIGHBORS,
    UNRELATED_HEBREW_WORDS,
    UNRELATED_WORDS,
)

__all__ = [
    "ALL_KEYBOARD_NEIGHBORS",
    "HEBREW_KEYBOARD_NEIGHBORS",
    "KEYBOARD_NEIGHBORS",
    "UNRELATED_HEBREW_WORDS",
    "UNRELATED_WORDS",
    "char_noise",
    "word_noise",
]


def _clamp_level(level: float) -> float:
    if not 0.0 <= level <= 1.0:
        raise ValueError(f"level must be between 0.0 and 1.0, got {level}")
    return level


def _keyboard_neighbor(ch: str, rng: random.Random) -> str:
    neighbors = ALL_KEYBOARD_NEIGHBORS.get(ch.lower())
    if not neighbors:
        return ch
    picked = rng.choice(neighbors)
    return picked.upper() if ch.isupper() else picked


def char_noise(text: str, level: float, seed: int) -> str:
    """Apply neighbor replacement, deletion, or swap to a fraction of letters."""
    level = _clamp_level(level)
    if level == 0.0 or not text:
        return text

    rng = random.Random(seed)
    chars = list(text)
    letter_indices = [i for i, ch in enumerate(chars) if ch.lower() in ALL_KEYBOARD_NEIGHBORS]
    count = round(len(letter_indices) * level)
    if count == 0:
        return text

    for idx in sorted(rng.sample(letter_indices, count)):
        ch = chars[idx]
        if not ch:
            continue
        op = rng.choice(("replace", "delete", "swap"))
        if op == "swap" and idx + 1 < len(chars) and chars[idx + 1].isalpha():
            chars[idx], chars[idx + 1] = chars[idx + 1], chars[idx]
        elif op == "delete":
            chars[idx] = ""
        else:
            chars[idx] = _keyboard_neighbor(ch, rng)
    return "".join(chars)


def _match_case(template: str, replacement: str) -> str:
    if template.isupper() and len(template) > 1:
        return replacement.upper()
    if template[0].isupper():
        return replacement.capitalize()
    return replacement


def _is_hebrew_token(token: str) -> bool:
    return bool(token) and ("\u05d0" <= token[0] <= "\u05ea")


def word_noise(text: str, level: float, seed: int) -> str:
    """Replace a fraction of alphabetic words (Latin or Hebrew) with random unrelated words."""
    level = _clamp_level(level)
    if level == 0.0 or not text:
        return text

    rng = random.Random(seed)
    tokens = re.findall(r"[A-Za-z]+|[\u05d0-\u05ea]+|[^A-Za-z\u05d0-\u05ea]+", text)
    word_indices = [
        i for i, tok in enumerate(tokens)
        if tok.isalpha() and (tok.isascii() or _is_hebrew_token(tok))
    ]
    count = round(len(word_indices) * level)
    if count == 0:
        return text

    for idx in sorted(rng.sample(word_indices, count)):
        orig = tokens[idx]
        if _is_hebrew_token(orig):
            replacement = rng.choice(UNRELATED_HEBREW_WORDS)
            while replacement == orig:
                replacement = rng.choice(UNRELATED_HEBREW_WORDS)
            tokens[idx] = replacement
        else:
            replacement = rng.choice(UNRELATED_WORDS)
            while replacement == orig.lower():
                replacement = rng.choice(UNRELATED_WORDS)
            tokens[idx] = _match_case(orig, replacement)
    return "".join(tokens)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Inject deterministic noise into UTF-8 text.")
    parser.add_argument("file", type=Path, help="Input UTF-8 text file")
    parser.add_argument("--type", choices=("char", "word"), required=True, help="Noise type")
    parser.add_argument("--level", type=float, default=0.2, help="Fraction in [0.0, 1.0]")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args(argv)

    text = args.file.read_text(encoding="utf-8")
    fn = char_noise if args.type == "char" else word_noise
    sys.stdout.write(fn(text, args.level, args.seed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
