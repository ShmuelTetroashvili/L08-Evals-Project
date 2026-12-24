"""Keyboard adjacency maps and unrelated word tables for deterministic noise injection."""

from __future__ import annotations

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
