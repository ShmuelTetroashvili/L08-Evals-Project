"""Stateless Antigravity CLI (agy) subprocess runner and JSON payload utilities."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import time
from typing import Any

TRANSLATOR_MODEL = "gemini-4-hydrogen-low"
JUDGE_MODEL = "gemini-4-carbon-medium"
SCHEMA_PATH = str(Path("versions") / "judge_schema.json")


def is_hebrew_text(text: str) -> bool:
    """Return True when the text is predominantly Hebrew (Unicode block U+0590..U+05FF)."""
    he_chars = sum(1 for ch in text if "\u0590" <= ch <= "\u05ff")
    en_chars = sum(1 for ch in text if ("A" <= ch <= "Z") or ("a" <= ch <= "z"))
    return he_chars > en_chars


def parse_json_payload(raw: str) -> dict[str, Any]:
    text = raw.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        return json.loads(fenced.group(1))
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        return json.loads(text[start : end + 1])
    raise ValueError(f"Could not parse JSON from output: {text[:300]!r}")


def call_agy(
    agy_path: str,
    prompt: str,
    model: str,
    json_schema: str | None = None,
    retries: int = 1,
) -> dict[str, Any]:
    cmd = [
        agy_path, "-p", prompt, "--model", model,
        "--output-format", "json", "--disable-slash-commands", "--print-timeout", "120s",
    ]
    if json_schema:
        cmd.extend(["--json-schema", json_schema])

    last_err: Exception | None = None
    for attempt in range(retries + 1):
        t0 = time.perf_counter()
        proc = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
        )
        elapsed = time.perf_counter() - t0
        try:
            data = parse_json_payload(proc.stdout)
            if proc.returncode != 0 or data.get("status") != "SUCCESS":
                raise RuntimeError(
                    f"agy failed (rc={proc.returncode}, status={data.get('status')}): "
                    f"{proc.stderr.strip() or proc.stdout[:300]}"
                )
            data.setdefault("duration_seconds", elapsed)
            return data
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(2.0)
    raise RuntimeError(f"agy call failed after retries: {last_err}")


def usage_tuple(data: dict[str, Any]) -> tuple[int, int, int, float]:
    usage = data.get("usage") or {}
    return (
        int(usage.get("input_tokens") or 0),
        int(usage.get("output_tokens") or 0),
        int(usage.get("thinking_tokens") or 0),
        float(data.get("duration_seconds") or 0.0),
    )


def extract_verdict(judge_data: dict[str, Any]) -> dict[str, Any]:
    verdict = judge_data.get("structured_output")
    if isinstance(verdict, dict):
        return verdict
    return parse_json_payload(str(judge_data.get("response") or ""))


def build_judge_input(
    judge_prompt: str, original: str, final: str, cos_sim: Any, lev_sim: Any
) -> str:
    return (
        f"{judge_prompt}\n\n"
        f"Precomputed metrics (do NOT run judge_tools.py):\n"
        f"- cosine_sim: {cos_sim}\n"
        f"- levenshtein_sim: {lev_sim}\n\n"
        f"ORIGINAL:\n{original}\n\nFINAL:\n{final}"
    )
