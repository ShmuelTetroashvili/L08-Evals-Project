"""Helper utilities for running stateless agy translation + judge loops."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import threading
import time
from typing import Any

import noise

TRANSLATOR_MODEL = "gemini-4-hydrogen-low"
JUDGE_MODEL = "gemini-4-carbon-medium"
SCHEMA_PATH = str(Path("versions") / "judge_schema.json")
METRICS_LOCK = threading.Lock()


def is_hebrew_text(text: str) -> bool:
    """Return True when the text is predominantly Hebrew (Unicode block U+0590..U+05FF)."""
    he_chars = sum(1 for ch in text if "\u0590" <= ch <= "\u05ff")
    en_chars = sum(1 for ch in text if ("A" <= ch <= "Z") or ("a" <= ch <= "z"))
    return he_chars > en_chars


def apply_noise(text: str, noise_type: str, level: float, seed: int) -> str:
    if noise_type == "none" or level == 0:
        return text
    if noise_type == "char":
        return noise.char_noise(text, level, seed)
    if noise_type == "word":
        return noise.word_noise(text, level, seed)
    raise ValueError(f"Unknown noise type: {noise_type}")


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
    agy_path: str, prompt: str, model: str, json_schema: str | None = None, retries: int = 1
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


def _usage_tuple(data: dict[str, Any]) -> tuple[int, int, int, float]:
    usage = data.get("usage") or {}
    return (
        int(usage.get("input_tokens") or 0),
        int(usage.get("output_tokens") or 0),
        int(usage.get("thinking_tokens") or 0),
        float(data.get("duration_seconds") or 0.0),
    )


def run_single_case(
    agy_path: str,
    prompts: dict[str, str],
    text_path: Path,
    noise_type: str,
    level: float,
    seed: int,
    judge_model: str = JUDGE_MODEL,
) -> dict[str, Any]:
    original = text_path.read_text(encoding="utf-8").strip()
    hebrew_src = is_hebrew_text(original)
    noisy = apply_noise(original, noise_type, level, seed)

    if hebrew_src:
        # Hebrew loop: HE -> EN -> FR -> HE
        en_data = call_agy(agy_path, f"{prompts['en']}\n\nTEXT:\n{noisy}", TRANSLATOR_MODEL)
        english = str(en_data.get("response") or "").strip()

        fr_data = call_agy(agy_path, f"{prompts['fr']}\n\nTEXT:\n{english}", TRANSLATOR_MODEL)
        french = str(fr_data.get("response") or "").strip()

        he_data = call_agy(agy_path, f"{prompts['he']}\n\nTEXT:\n{french}", TRANSLATOR_MODEL)
        final = str(he_data.get("response") or "").strip()

        step_datas = (en_data, fr_data, he_data)
        source_lang = "he"
        loop_dir = "HE->EN->FR->HE"
        step_fields: dict[str, str] = {
            "english": english,
            "french": french,
            "hebrew": final,
            "final": final,
        }
    else:
        # English loop: EN -> FR -> HE -> EN
        fr_data = call_agy(agy_path, f"{prompts['fr']}\n\nTEXT:\n{noisy}", TRANSLATOR_MODEL)
        french = str(fr_data.get("response") or "").strip()

        he_data = call_agy(agy_path, f"{prompts['he']}\n\nTEXT:\n{french}", TRANSLATOR_MODEL)
        hebrew = str(he_data.get("response") or "").strip()

        en_data = call_agy(agy_path, f"{prompts['en']}\n\nTEXT:\n{hebrew}", TRANSLATOR_MODEL)
        final = str(en_data.get("response") or "").strip()

        step_datas = (fr_data, he_data, en_data)
        source_lang = "en"
        loop_dir = "EN->FR->HE->EN"
        step_fields = {
            "french": french,
            "hebrew": hebrew,
            "final": final,
        }

    import judge_tools

    with METRICS_LOCK:
        metrics = judge_tools.compare_texts(original, final)

    judge_input = (
        f"{prompts['judge']}\n\n"
        f"Precomputed metrics (do NOT run judge_tools.py):\n"
        f"- cosine_sim: {metrics['cosine_sim']}\n"
        f"- levenshtein_sim: {metrics['levenshtein_sim']}\n\n"
        f"ORIGINAL:\n{original}\n\nFINAL:\n{final}"
    )
    judge_data = call_agy(agy_path, judge_input, judge_model, json_schema=SCHEMA_PATH)
    verdict = judge_data.get("structured_output")
    if not isinstance(verdict, dict):
        verdict = parse_json_payload(str(judge_data.get("response") or ""))

    stats = [_usage_tuple(d) for d in (*step_datas, judge_data)]
    lvl_val = 0 if level == 0 else level
    return {
        "id": f"{text_path.stem}_{noise_type}_{lvl_val}_s{seed}",
        "text": text_path.stem,
        "source_lang": source_lang,
        "loop": loop_dir,
        "noise": noise_type,
        "level": lvl_val,
        "seed": seed,
        "judge_model": judge_model,
        "original": original,
        "noisy": noisy,
        **step_fields,
        "cosine_sim": metrics["cosine_sim"],
        "levenshtein_sim": metrics["levenshtein_sim"],
        "judge": verdict,
        "judge_score": verdict.get("score"),
        "meaning_preserved": verdict.get("meaning_preserved"),
        "input_tokens": sum(s[0] for s in stats),
        "output_tokens": sum(s[1] for s in stats),
        "thinking_tokens": sum(s[2] for s in stats),
        "cost_usd": 0.0,
        "seconds": round(sum(s[3] for s in stats), 3),
    }
