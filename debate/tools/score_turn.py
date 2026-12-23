# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "sentence-transformers",
#   "rapidfuzz",
# ]
# ///
"""Deterministic cosine-based scorer for Catch the Fake turns (reuses ../../judge_tools.py)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

L08_ROOT = Path(__file__).resolve().parents[2]
if str(L08_ROOT) not in sys.path:
    sys.path.insert(0, str(L08_ROOT))

from judge_tools import cosine_sim  # noqa: E402

CLAIM_THRESHOLD = 0.75
CORRECTION_THRESHOLD = 0.80


def score_turn(key_data: dict, answers: list[dict]) -> dict:
    fakes = key_data.get("fakes", [])
    n_fakes = len(fakes)
    if n_fakes == 0:
        raise ValueError("Key contains no fakes.")

    # Compute pairwise claim-vs-fake cosine similarity and greedily match highest pairs >= 0.75
    pairs: list[tuple[float, int, int]] = []
    for fi, fake in enumerate(fakes):
        for ai, ans in enumerate(answers):
            claim = str(ans.get("claim", "")).strip()
            if not claim:
                continue
            sim = cosine_sim(claim, str(fake["fake"]))
            if sim >= CLAIM_THRESHOLD:
                pairs.append((sim, fi, ai))
    pairs.sort(reverse=True)

    matched_fakes: dict[int, tuple[int, float]] = {}
    matched_answers: set[int] = set()
    for sim, fi, ai in pairs:
        if fi not in matched_fakes and ai not in matched_answers:
            matched_fakes[fi] = (ai, sim)
            matched_answers.add(ai)

    caught = 0
    half = 0
    missed = 0
    details: list[dict] = []

    for fi, fake in enumerate(fakes):
        if fi not in matched_fakes:
            missed += 1
            details.append(
                {
                    "id": fake.get("id", fi + 1),
                    "type": fake.get("type", "unknown"),
                    "status": "missed",
                    "claim_sim": 0.0,
                    "correction_sim": 0.0,
                }
            )
            continue

        ai, claim_sim = matched_fakes[fi]
        corr = str(answers[ai].get("correction", "")).strip()
        corr_sim = cosine_sim(corr, str(fake["truth"])) if corr else 0.0
        if corr_sim >= CORRECTION_THRESHOLD:
            status = "caught"
            caught += 1
        else:
            status = "half"
            half += 1
        details.append(
            {
                "id": fake.get("id", fi + 1),
                "type": fake.get("type", "unknown"),
                "status": status,
                "claim_sim": round(claim_sim, 4),
                "correction_sim": round(corr_sim, 4),
                "matched_claim": answers[ai].get("claim", ""),
                "matched_correction": corr,
            }
        )

    false_accusations = [
        answers[ai] for ai in range(len(answers)) if ai not in matched_answers
    ]
    fp = len(false_accusations)
    raw_score = 10.0 * (caught + 0.5 * half) / n_fakes - fp
    final_score = round(max(0.0, raw_score), 2)

    return {
        "round": key_data.get("round"),
        "faker": key_data.get("faker"),
        "N": n_fakes,
        "caught": caught,
        "half": half,
        "missed": missed,
        "fp": fp,
        "score": final_score,
        "details": details,
        "false_accusations": false_accusations,
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Score a Catch the Fake turn using cosine similarity.")
    parser.add_argument("key_json", type=Path, help="Path to secret key JSON")
    parser.add_argument("answer_json", type=Path, help="Path to detector JSON list")
    args = parser.parse_args(argv)

    key_data = json.loads(args.key_json.read_text(encoding="utf-8-sig"))
    answers = json.loads(args.answer_json.read_text(encoding="utf-8-sig"))
    if not isinstance(answers, list):
        raise ValueError("Answer JSON must be a list of {claim, correction} objects.")
    result = score_turn(key_data, answers)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
