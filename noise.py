"""Deterministic character-level and word-level text noise generator."""

from __future__ import annotations

import argparse
from pathlib import Path
import random
import re
import sys

KEYBOARD_NEIGHBORS: dict[str, str] = {
    "q": "wa", "w": "qase", "e": "wsdr", "r": "edft", "t": "rfgy",
    "y": "tghu", "u": "yhji", "i": "ujko", "o": "iklp", "p": "ol",
    "a": "qwsz", "s": "qwedxza", "d": "wersfcx", "f": "ertdgvc", "g": "rtyfhvb",
    "h": "tyugjbn", "j": "yuihknm", "k": "uiojlm", "l": "iopk",
    "z": "asx", "x": "zsdc", "c": "xdfv", "v": "cfgb", "b": "vghn",
    "n": "bhjm", "m": "njk",
}

# Standard Israeli SI-1452 Hebrew keyboard adjacency map (all 27 Hebrew letters).
HEBREW_KEYBOARD_NEIGHBORS: dict[str, str] = {
    "ק": "רדג", "ר": "קאגכ", "א": "רטכע", "ט": "אועי",
    "ו": "טןיח", "ן": "וםחל", "ם": "ןפלך", "פ": "םךף",
    "ש": "דז", "ד": "קשגזס", "ג": "קרדכסב", "כ": "ראגעבה",
    "ע": "אטכיהנ", "י": "טועחנמ", "ח": "וןילמצ", "ל": "ןםחךצת",
    "ך": "םפלףתץ", "ף": "פךץ",
    "ז": "שדס", "ס": "דגזב", "ב": "גכסה", "ה": "כעבנ",
    "נ": "עיהמ", "מ": "יחנצ", "צ": "חלמת", "ת": "לךצץ", "ץ": "ךףת",
}

ALL_KEYBOARD_NEIGHBORS: dict[str, str] = {
    **KEYBOARD_NEIGHBORS,
    **HEBREW_KEYBOARD_NEIGHBORS,
}

UNRELATED_WORDS: tuple[str, ...] = (
    "banana", "spaceship", "violin", "penguin", "umbrella", "volcano",
    "cactus", "submarine", "pancake", "telescope", "flamingo", "accordion",
    "lighthouse", "pineapple", "trampoline", "hedgehog", "chandelier",
    "boomerang", "avocado", "carousel", "skateboard", "marshmallow",
    "kangaroo", "saxophone", "snowflake", "teacup", "windmill", "compass",
    "jellyfish", "pretzel", "hammock", "lantern", "giraffe", "origami",
    "cucumber", "backpack", "waterfall", "glacier", "squirrel", "suitcase",
    "broccoli", "butterfly", "trombone", "cinnamon", "dolphin", "mushroom",
    "parachute", "coconut", "labyrinth", "peacock", "pumpkin", "anchor",
    "bicycle", "kazoo", "tornado", "walrus", "teapot", "igloo", "magnet",
)

UNRELATED_HEBREW_WORDS: tuple[str, ...] = (
    "בננה", "חללית", "כינור", "פינגווין", "מטרייה", "קקטוס",
    "צוללת", "פנקייק", "טלסקופ", "פלמינגו", "אקורדיון", "מגדלור",
    "אננס", "טרמפולינה", "קיפוד", "נברשת", "בומרנג", "אבוקדו",
    "קרוסלה", "סקייטבורד", "מרשמלו", "קנגורו", "סקסופון", "ספל",
    "טחנה", "מצפן", "מדוזה", "בייגלה", "ערסל", "פנס",
    "אוריגמי", "מלפפון", "תרמיל", "מפל", "קרחון", "סנאי",
    "מזוודה", "ברוקולי", "פרפר", "טרומבון", "קינמון", "דולפין",
    "פטרייה", "מצנח", "קוקוס", "מבוך", "טווס", "דלעת",
    "עוגן", "אופניים", "טורנדו", "ניבתן", "קומקום", "איגלו",
    "מגנט", "תמנון", "מגף", "כדורגל", "עפיפון",
)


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
