# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Compute the SHA-256 hex digest of a file (cryptographic lock for Catch the Fake keys)."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import sys


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Print SHA-256 hex digest of FILE.")
    parser.add_argument("file", type=Path, help="Path to key JSON file")
    args = parser.parse_args(argv)
    if not args.file.exists():
        print(f"ERROR: File not found: {args.file}", file=sys.stderr)
        return 1
    print(sha256_file(args.file))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
