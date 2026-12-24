# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Self-test for debate/tools/score_turn.py covering caught, half, missed, and fp."""

from __future__ import annotations

import json
from pathlib import Path
import sys

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from score_turn import score_turn  # noqa: E402

SAMPLE_KEY = {
    "round": 0,
    "faker": "selftest",
    "fakes": [
        {
            "id": 1, "type": "wrong_place",
            "fake": "The Eiffel Tower was constructed in Madrid in 1889.",
            "truth": "The Eiffel Tower was constructed in Paris in 1889.",
        },
        {
            "id": 2, "type": "number",
            "fake": "Water freezes at 50 degrees Celsius at standard atmospheric pressure.",
            "truth": "Water freezes at 0 degrees Celsius at standard atmospheric pressure.",
        },
        {
            "id": 3, "type": "name",
            "fake": "Marie Curie discovered penicillin in 1928.",
            "truth": "Alexander Fleming discovered penicillin in 1928.",
        },
    ],
}

SAMPLE_ANSWERS = [
    {
        "claim": "The Eiffel Tower was built in Madrid in 1889.",
        "correction": "The Eiffel Tower was built in Paris in 1889.",
    },
    {
        "claim": "Water freezes at 50 degrees Celsius at standard pressure.",
        "correction": "Bananas grow mostly on tropical islands near the equator.",
    },
    {
        "claim": "Mount Everest is the highest mountain above sea level on Earth.",
        "correction": "Mount Everest rises in the Himalayas.",
    },
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    result = score_turn(SAMPLE_KEY, SAMPLE_ANSWERS)
    assert (result["caught"], result["half"], result["missed"], result["fp"]) == (1, 1, 1, 1), result
    assert result["score"] == 4.0, f"Expected score=4.0, got {result['score']}"

    out_path = TOOLS_DIR / "selftest_output.txt"
    report = (
        "score_turn.py self-test PASSED: caught=1, half=1, missed=1, fp=1, score=4.0\n\n"
        + json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )
    out_path.write_text(report, encoding="utf-8", newline="\n")
    print(report, end="")
    print(f"Saved {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
