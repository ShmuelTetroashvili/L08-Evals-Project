# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Compare two blind human annotation sheets by id, report agreement & Cohen's kappa, and build consensus."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys


def parse_bool(val: object, field: str, row_id: str) -> bool:
    text = ("" if val is None else str(val)).strip().lower()
    if text in {"yes", "y", "true", "1"}:
        return True
    if text in {"no", "n", "false", "0"}:
        return False
    raise ValueError(
        f"Invalid '{field}' value {val!r} for row '{row_id}' (expected yes/no)."
    )


def interpret_kappa(kappa: float) -> str:
    if kappa < 0.0:
        return "poor (worse than chance)"
    if kappa <= 0.20:
        return "slight"
    if kappa <= 0.40:
        return "fair"
    if kappa <= 0.60:
        return "moderate"
    if kappa <= 0.80:
        return "substantial"
    return "almost perfect"


def load_sheet(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Annotation sheet not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"Annotation sheet is empty: {path}")
    required = {"id", "original", "final", "human_kept"}
    missing_cols = required - set(rows[0].keys())
    if missing_cols:
        raise ValueError(f"{path} is missing required column(s): {sorted(missing_cols)}")
    return rows


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Compute inter-annotator agreement and Cohen's kappa between human_a.csv and human_b.csv."
    )
    parser.add_argument("--human-a", type=Path, default=Path("results") / "human_a.csv")
    parser.add_argument("--human-b", type=Path, default=Path("results") / "human_b.csv")
    parser.add_argument("--out", type=Path, default=Path("results") / "human_consensus.csv")
    args = parser.parse_args(argv)

    rows_a = load_sheet(args.human_a)
    rows_b = load_sheet(args.human_b)

    map_a = {r["id"]: r for r in rows_a}
    map_b = {r["id"]: r for r in rows_b}
    if len(map_a) != len(rows_a) or len(map_b) != len(rows_b):
        raise ValueError("Duplicate row IDs found in human_a.csv or human_b.csv.")

    only_a = sorted(set(map_a) - set(map_b))
    only_b = sorted(set(map_b) - set(map_a))
    if only_a or only_b:
        raise ValueError(
            f"ID mismatch between {args.human_a} and {args.human_b}: "
            f"only_in_a={only_a[:5]} ({len(only_a)}), only_in_b={only_b[:5]} ({len(only_b)})"
        )

    blank_a = [r["id"] for r in rows_a if not (r.get("human_kept") or "").strip()]
    blank_b = [r["id"] for r in rows_b if not (r.get("human_kept") or "").strip()]
    if blank_a or blank_b:
        print(
            f"ERROR: Blank 'human_kept' labels found — "
            f"{args.human_a}: {len(blank_a)}/{len(rows_a)} blank, "
            f"{args.human_b}: {len(blank_b)}/{len(rows_b)} blank.\n"
            f"Please fill 'human_kept' with 'yes' or 'no' in both files and re-run agreement.py.",
            file=sys.stderr,
        )
        return 1

    both_yes = 0
    a_yes_b_no = 0
    a_no_b_yes = 0
    both_no = 0
    disagreements: list[tuple[str, str, str]] = []
    consensus_rows: list[dict[str, str]] = []

    for row_a in rows_a:
        rid = row_a["id"]
        row_b = map_b[rid]
        ya = parse_bool(row_a["human_kept"], "human_kept (A)", rid)
        yb = parse_bool(row_b["human_kept"], "human_kept (B)", rid)
        sa = "yes" if ya else "no"
        sb = "yes" if yb else "no"

        if ya and yb:
            both_yes += 1
            consensus_val = "yes"
        elif ya and not yb:
            a_yes_b_no += 1
            consensus_val = "RESOLVE"
            disagreements.append((rid, sa, sb))
        elif (not ya) and yb:
            a_no_b_yes += 1
            consensus_val = "RESOLVE"
            disagreements.append((rid, sa, sb))
        else:
            both_no += 1
            consensus_val = "no"

        consensus_rows.append(
            {
                "id": rid,
                "original": row_a["original"],
                "final": row_a["final"],
                "human_a": sa,
                "human_b": sb,
                "human_kept": consensus_val,
            }
        )

    n = len(rows_a)
    agreed = both_yes + both_no
    p_o = agreed / n
    p_a_yes = (both_yes + a_yes_b_no) / n
    p_b_yes = (both_yes + a_no_b_yes) / n
    p_e = (p_a_yes * p_b_yes) + ((1.0 - p_a_yes) * (1.0 - p_b_yes))
    if abs(1.0 - p_e) < 1e-12:
        kappa = 1.0 if agreed == n else 0.0
    else:
        kappa = (p_o - p_e) / (1.0 - p_e)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["id", "original", "final", "human_a", "human_b", "human_kept"]
    with args.out.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(consensus_rows)

    print(f"Compared {n} paired rows: {args.human_a} vs {args.human_b}")
    print(f"Contingency: both_yes={both_yes}, both_no={both_no}, A=yes/B=no={a_yes_b_no}, A=no/B=yes={a_no_b_yes}")
    print(f"Agreement:     {agreed}/{n} ({p_o * 100:.1f}%)")
    print(f"Chance (p_e):  {p_e * 100:.1f}%")
    print(f"Cohen's kappa: {kappa:.4f} ({interpret_kappa(kappa)})")
    print(f"Disagreements: {len(disagreements)}")
    if disagreements:
        for rid, sa, sb in disagreements:
            print(f"  - {rid}: human_a={sa}, human_b={sb}  -> marked RESOLVE in {args.out}")
    else:
        print("  (none)")
    print(f"Saved {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
