# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "sentence-transformers",
#   "rapidfuzz",
# ]
# ///
"""String and semantic similarity metrics for translation evaluation."""

from __future__ import annotations

import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import sys

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from rapidfuzz.distance import Levenshtein
from sentence_transformers import SentenceTransformer

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

SELFTEST_ORIG = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
SELFTEST_R1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
SELFTEST_R3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."


@lru_cache(maxsize=1)
def _load_model() -> SentenceTransformer:
    try:
        return SentenceTransformer(MODEL_NAME, local_files_only=True)
    except Exception:
        return SentenceTransformer(MODEL_NAME)


def levenshtein_sim(a: str, b: str) -> float:
    """Return 1 - Levenshtein_distance(a, b) / max(len(a), len(b))."""
    denom = max(len(a), len(b))
    if denom == 0:
        return 1.0
    return 1.0 - (Levenshtein.distance(a, b) / denom)


def cosine_sim(a: str, b: str) -> float:
    """Return cosine similarity of normalized MiniLM sentence embeddings."""
    model = _load_model()
    vecs = model.encode([a, b], normalize_embeddings=True, show_progress_bar=False)
    return float(vecs[0] @ vecs[1])


def compare_texts(a: str, b: str) -> dict[str, float]:
    """Compute Levenshtein similarity, cosine similarity, and cosine distance."""
    lev = levenshtein_sim(a, b)
    cos = cosine_sim(a, b)
    return {
        "levenshtein_sim": round(lev, 6),
        "cosine_sim": round(cos, 6),
        "cosine_dist": round(1.0 - cos, 6),
    }


def run_selftest() -> None:
    """Print the Slide 22 paradox table comparing ORIG vs R1 and ORIG vs R3."""
    rows = [
        ("ORIG vs R1 (meaning kept)", compare_texts(SELFTEST_ORIG, SELFTEST_R1)),
        ("ORIG vs R3 (meaning flipped)", compare_texts(SELFTEST_ORIG, SELFTEST_R3)),
    ]
    print("Slide 22 Paradox Self-Test")
    print(f"ORIG: {SELFTEST_ORIG}")
    print(f"R1:   {SELFTEST_R1}")
    print(f"R3:   {SELFTEST_R3}\n")
    print(f"{'Pair':<30} | {'levenshtein_sim':>15} | {'cosine_sim':>10} | {'cosine_dist':>11}")
    print("-" * 75)
    for label, m in rows:
        print(
            f"{label:<30} | {m['levenshtein_sim']:15.6f} | "
            f"{m['cosine_sim']:10.6f} | {m['cosine_dist']:11.6f}"
        )


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Compare two UTF-8 text files and print JSON similarity metrics."
    )
    parser.add_argument("file_a", nargs="?", type=Path, help="First UTF-8 text file")
    parser.add_argument("file_b", nargs="?", type=Path, help="Second UTF-8 text file")
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="Run the Slide 22 paradox table (ORIG vs R1 and ORIG vs R3)",
    )
    args = parser.parse_args(argv)

    if args.selftest:
        run_selftest()
        return 0
    if args.file_a is None or args.file_b is None:
        parser.error("Provide both file_a and file_b, or pass --selftest.")

    text_a = args.file_a.read_text(encoding="utf-8")
    text_b = args.file_b.read_text(encoding="utf-8")
    print(json.dumps(compare_texts(text_a, text_b), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
