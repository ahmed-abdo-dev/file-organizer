"""Command line: python3 -m organizer ~/Downloads --apply"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .apply import apply_plan, undo
from .plan import build_plan, describe


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="organizer",
        description="Sort a folder of files into subfolders by type or by date. Dry run unless you pass --apply.",
    )
    parser.add_argument("folder", help="the folder to tidy")
    parser.add_argument("--apply", action="store_true", help="actually move the files (default: show the plan only)")
    parser.add_argument("--by", choices=["type", "date"], default="type", help="sort by file type or by modified date")
    parser.add_argument("--include-hidden", action="store_true", help="also move files whose name starts with a dot")
    parser.add_argument("--undo", action="store_true", help="undo the last run in this folder")
    args = parser.parse_args(argv)

    root = Path(args.folder)
    if not root.is_dir():
        print(f"error: {root} is not a folder", file=sys.stderr)
        return 1

    if args.undo:
        try:
            restored = undo(root)
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"Restored {len(restored)} file(s) in {root}:")
        for name in restored:
            print(f"  {name}")
        return 0

    try:
        plan = build_plan(root, by=args.by, include_hidden=args.include_hidden)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.apply and plan:
        try:
            manifest = apply_plan(plan, root)
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(describe(plan, root, applied=True))
        print(f"\nUndo this run with: python3 -m organizer {root} --undo")
        print(f"Manifest: {manifest.name}")
        return 0

    print(describe(plan, root, applied=False))
    return 0
