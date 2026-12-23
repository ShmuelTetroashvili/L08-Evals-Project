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
    dist = Levenshtein.distance(a, b)
    return 1.0 - (dist / denom)


def cosine_sim(a: str, b: str) -> float:
    """Return cosine similarity of normalized MiniLM sentence embeddings."""
    model = _load_model()
    vecs = model.encode(
        [a, b],
        normalize_embeddings=True,
        show_progress_bar=False,
    )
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


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Compare two UTF-8 text files and print JSON similarity metrics."
    )
    parser.add_argument("file_a", type=Path, help="First UTF-8 text file")
    parser.add_argument("file_b", type=Path, help="Second UTF-8 text file")
    args = parser.parse_args(argv)

    text_a = args.file_a.read_text(encoding="utf-8")
    text_b = args.file_b.read_text(encoding="utf-8")
    result = compare_texts(text_a, text_b)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
