# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Compare blind human annotation sheets by id, report Cohen's kappa, and build consensus."""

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
    raise ValueError(f"Invalid '{field}' value {val!r} for row '{row_id}' (expected yes/no).")


def interpret_kappa(kappa: float) -> str:
    for limit, label in ((0.0, "poor (worse than chance)"), (0.20, "slight"),
                         (0.40, "fair"), (0.60, "moderate"), (0.80, "substantial")):
        if kappa < limit if limit == 0.0 else kappa <= limit:
            return label
    return "almost perfect"


def load_sheet(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Annotation sheet not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"Annotation sheet is empty: {path}")
    missing = {"id", "original", "final", "human_kept"} - set(rows[0].keys())
    if missing:
        raise ValueError(f"{path} is missing required column(s): {sorted(missing)}")
    return rows


def is_resolved_consensus(path: Path) -> bool:
    """Return True if path exists, has rows, and every row has a resolved yes/no human_kept."""
    if not path.exists():
        return False
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return bool(rows) and all(
        (r.get("human_kept") or "").strip().lower() in {"yes", "no"} for r in rows
    )


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Compute inter-annotator agreement and Cohen's kappa between human_a and human_b."
    )
    parser.add_argument("--human-a", type=Path, default=Path("results") / "human_a.csv")
    parser.add_argument("--human-b", type=Path, default=Path("results") / "human_b.csv")
    parser.add_argument("--out", type=Path, default=Path("results") / "human_consensus.csv")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite an existing resolved consensus CSV")
    args = parser.parse_args(argv)

    rows_a, rows_b = load_sheet(args.human_a), load_sheet(args.human_b)
    map_a, map_b = {r["id"]: r for r in rows_a}, {r["id"]: r for r in rows_b}
    if len(map_a) != len(rows_a) or len(map_b) != len(rows_b):
        raise ValueError("Duplicate row IDs found in human_a.csv or human_b.csv.")
    only_a, only_b = sorted(set(map_a) - set(map_b)), sorted(set(map_b) - set(map_a))
    if only_a or only_b:
        raise ValueError(f"ID mismatch: only_in_a={only_a[:5]} ({len(only_a)}), only_in_b={only_b[:5]} ({len(only_b)})")

    blank_a = [r["id"] for r in rows_a if not (r.get("human_kept") or "").strip()]
    blank_b = [r["id"] for r in rows_b if not (r.get("human_kept") or "").strip()]
    if blank_a or blank_b:
        print(
            f"ERROR: Blank labels — {args.human_a}: {len(blank_a)}/{len(rows_a)}, "
            f"{args.human_b}: {len(blank_b)}/{len(rows_b)}. Fill yes/no and re-run.",
            file=sys.stderr,
        )
        return 1

    both_yes = a_yes_b_no = a_no_b_yes = both_no = 0
    disagreements: list[tuple[str, str, str]] = []
    consensus_rows: list[dict[str, str]] = []
    for row_a in rows_a:
        rid = row_a["id"]
        ya = parse_bool(row_a["human_kept"], "human_kept (A)", rid)
        yb = parse_bool(map_b[rid]["human_kept"], "human_kept (B)", rid)
        sa, sb = ("yes" if ya else "no"), ("yes" if yb else "no")
        if ya and yb:
            both_yes += 1
            val = "yes"
        elif (not ya) and (not yb):
            both_no += 1
            val = "no"
        else:
            if ya:
                a_yes_b_no += 1
            else:
                a_no_b_yes += 1
            val = "RESOLVE"
            disagreements.append((rid, sa, sb))
        consensus_rows.append({
            "id": rid, "original": row_a["original"], "final": row_a["final"],
            "human_a": sa, "human_b": sb, "human_kept": val,
        })

    n = len(rows_a)
    agreed = both_yes + both_no
    p_o = agreed / n
    p_a, p_b = (both_yes + a_yes_b_no) / n, (both_yes + a_no_b_yes) / n
    p_e = (p_a * p_b) + ((1.0 - p_a) * (1.0 - p_b))
    kappa = (1.0 if agreed == n else 0.0) if abs(1.0 - p_e) < 1e-12 else (p_o - p_e) / (1.0 - p_e)

    print(f"Compared {n} paired rows: {args.human_a} vs {args.human_b}")
    print(f"Contingency: both_yes={both_yes}, both_no={both_no}, A=yes/B=no={a_yes_b_no}, A=no/B=yes={a_no_b_yes}")
    print(f"Agreement:     {agreed}/{n} ({p_o * 100:.1f}%)")
    print(f"Chance (p_e):  {p_e * 100:.1f}%")
    print(f"Cohen's kappa: {kappa:.4f} ({interpret_kappa(kappa)})")
    print(f"Disagreements: {len(disagreements)}")
    for rid, sa, sb in disagreements:
        print(f"  - {rid}: human_a={sa}, human_b={sb}")
    if not disagreements:
        print("  (none)")

    if not args.overwrite and is_resolved_consensus(args.out):
        print(f"Kept existing resolved {args.out} (no RESOLVE rows; pass --overwrite to replace).")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = ["id", "original", "final", "human_a", "human_b", "human_kept"]
        with args.out.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(consensus_rows)
        print(f"Saved {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
