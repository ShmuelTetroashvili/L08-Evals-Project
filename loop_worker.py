"""Single-case translation loop and re-judging worker functions."""

from __future__ import annotations

from pathlib import Path
import threading
from typing import Any

from agy_runner import (
    JUDGE_MODEL,
    SCHEMA_PATH,
    TRANSLATOR_MODEL,
    build_judge_input,
    call_agy,
    extract_verdict,
    is_hebrew_text,
    usage_tuple,
)
import noise

METRICS_LOCK = threading.Lock()


def apply_noise(text: str, noise_type: str, level: float, seed: int) -> str:
    if noise_type == "none" or level == 0:
        return text
    if noise_type == "char":
        return noise.char_noise(text, level, seed)
    if noise_type == "word":
        return noise.word_noise(text, level, seed)
    raise ValueError(f"Unknown noise type: {noise_type}")


def _translate_loop(
    agy_path: str, prompts: dict[str, str], noisy: str, hebrew_src: bool
) -> tuple[str, str, str, dict[str, str], tuple[dict[str, Any], ...]]:
    if hebrew_src:
        en_data = call_agy(agy_path, f"{prompts['en']}\n\nTEXT:\n{noisy}", TRANSLATOR_MODEL)
        english = str(en_data.get("response") or "").strip()
        fr_data = call_agy(agy_path, f"{prompts['fr']}\n\nTEXT:\n{english}", TRANSLATOR_MODEL)
        french = str(fr_data.get("response") or "").strip()
        he_data = call_agy(agy_path, f"{prompts['he']}\n\nTEXT:\n{french}", TRANSLATOR_MODEL)
        final = str(he_data.get("response") or "").strip()
        fields = {"english": english, "french": french, "hebrew": final, "final": final}
        return final, "he", "HE->EN->FR->HE", fields, (en_data, fr_data, he_data)

    fr_data = call_agy(agy_path, f"{prompts['fr']}\n\nTEXT:\n{noisy}", TRANSLATOR_MODEL)
    french = str(fr_data.get("response") or "").strip()
    he_data = call_agy(agy_path, f"{prompts['he']}\n\nTEXT:\n{french}", TRANSLATOR_MODEL)
    hebrew = str(he_data.get("response") or "").strip()
    en_data = call_agy(agy_path, f"{prompts['en']}\n\nTEXT:\n{hebrew}", TRANSLATOR_MODEL)
    final = str(en_data.get("response") or "").strip()
    fields = {"french": french, "hebrew": hebrew, "final": final}
    return final, "en", "EN->FR->HE->EN", fields, (fr_data, he_data, en_data)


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
    noisy = apply_noise(original, noise_type, level, seed)
    final, source_lang, loop_dir, step_fields, step_datas = _translate_loop(
        agy_path, prompts, noisy, is_hebrew_text(original)
    )

    import judge_tools

    with METRICS_LOCK:
        metrics = judge_tools.compare_texts(original, final)

    judge_input = build_judge_input(
        prompts["judge"], original, final, metrics["cosine_sim"], metrics["levenshtein_sim"]
    )
    judge_data = call_agy(agy_path, judge_input, judge_model, json_schema=SCHEMA_PATH)
    verdict = extract_verdict(judge_data)

    stats = [usage_tuple(d) for d in (*step_datas, judge_data)]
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


def rejudge_one(
    agy_path: str, judge_prompt: str, src_rec: dict[str, Any], judge_model: str
) -> dict[str, Any]:
    original, final = str(src_rec["original"]), str(src_rec["final"])
    judge_input = build_judge_input(
        judge_prompt, original, final, src_rec["cosine_sim"], src_rec["levenshtein_sim"]
    )
    judge_data = call_agy(agy_path, judge_input, judge_model, json_schema=SCHEMA_PATH)
    verdict = extract_verdict(judge_data)
    in_tok, out_tok, think_tok, secs = usage_tuple(judge_data)

    out_rec = dict(src_rec)
    if not out_rec.get("source_lang"):
        out_rec["source_lang"] = "he" if is_hebrew_text(original) else "en"
    out_rec.update({
        "judge_model": judge_model,
        "judge": verdict,
        "judge_score": verdict.get("score"),
        "meaning_preserved": verdict.get("meaning_preserved"),
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "thinking_tokens": think_tok,
        "cost_usd": 0.0,
        "seconds": round(secs, 3),
    })
    return out_rec
