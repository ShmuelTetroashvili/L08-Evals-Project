"""Markdown report generation for paired permutation A/B tests."""

from __future__ import annotations

from ab_stats import ALPHA, N_PERMS, SEED


def build_conclusion(
    results: dict[str, dict[str, float]], label_a: str, label_b: str, two_sided: bool
) -> str:
    sig = [name for name, res in results.items() if res["p_value"] < ALPHA]
    if two_sided:
        if sig:
            parts = [
                f"`{m}` (mean diff {results[m]['mean_diff']:+.4f}, p={results[m]['p_value']:.4f}, d={results[m]['effect_size']:+.4f})"
                for m in sig
            ]
            return f"We reject H0 at alpha={ALPHA}: {label_b} differs significantly from {label_a} on " + " and ".join(parts) + "."
        parts = [
            f"`{m}` (mean diff {results[m]['mean_diff']:+.4f}, p={results[m]['p_value']:.4f}, d={results[m]['effect_size']:+.4f})"
            for m in results
        ]
        return f"We fail to reject H0 at alpha={ALPHA}: no statistically significant difference was found between {label_b} and {label_a} on " + " or ".join(parts) + "."

    if len(sig) == len(results):
        parts = [f"`{m}` (p={results[m]['p_value']:.4f})" for m in results]
        return f"We reject H0 at alpha={ALPHA}: {label_b} significantly outperforms {label_a} on " + " and ".join(parts) + "."
    if sig:
        nonsig = [m for m in results if m not in sig]
        return (
            f"We reject H0 for {', '.join(sig)} (p<{ALPHA}), but fail to reject H0 for "
            f"{', '.join(nonsig)}, showing mixed evidence for {label_b} over {label_a}."
        )
    parts = [f"`{m}` (mean diff {results[m]['mean_diff']:+.4f}, p={results[m]['p_value']:.4f})" for m in results]
    return f"We fail to reject H0 at alpha={ALPHA}: neither " + " nor ".join(parts) + f" shows a statistically significant improvement for {label_b} over {label_a}."


def format_report(
    title: str,
    label_a: str,
    label_b: str,
    n_keys: int,
    two_sided: bool,
    results: dict[str, dict[str, float]],
    mp_agree_str: str,
    human_note: str | None,
) -> str:
    side_label = "Two-sided" if two_sided else "One-sided"
    if two_sided:
        h0_text = (
            f"There is no systematic difference between {label_b} and {label_a} "
            f"(two-sided paired permutation test, mean({label_b} - {label_a}) = 0, "
            f"{N_PERMS:,} random sign flips, seed={SEED}, n={n_keys} paired conditions)."
        )
    else:
        h0_text = (
            f"{label_b} is not better than {label_a} "
            f"(one-sided paired permutation test, {label_b} > {label_a}, "
            f"{N_PERMS:,} random sign flips, seed={SEED}, n={n_keys} paired conditions)."
        )

    conclusion = build_conclusion(results, label_a, label_b, two_sided)
    lines = [
        f"# {title}",
        "",
        f"**H0:** {h0_text}",
        "",
        f"| Metric | n | Mean ({label_a}) | Mean ({label_b}) | Mean Diff (B - A) | {side_label} p-value | Effect Size (mean diff / sd diff) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, res in results.items():
        lines.append(
            f"| `{name}` | {int(res['n'])} | {res['mean_a']:.4f} | {res['mean_b']:.4f} | "
            f"{res['mean_diff']:+.4f} | {res['p_value']:.4f} | {res['effect_size']:+.4f} |"
        )
    if mp_agree_str:
        lines.extend(["", mp_agree_str])
    if human_note:
        lines.extend(["", f"**Human-label accuracy note:** {human_note}"])
    lines.extend(["", f"**Conclusion:** {conclusion}", ""])
    return "\n".join(lines)
