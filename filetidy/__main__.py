"""CLI: python -m filetidy <folder> [--by category|ext|date|size] [--apply|--undo]"""

import argparse
import sys

from .core import MANIFEST_NAME, apply_plan, plan, undo


def build_parser():
    p = argparse.ArgumentParser(prog="filetidy", description=__doc__)
    p.add_argument("folder", help="folder to organize")
    p.add_argument("--by", default="category", choices=["category", "ext", "date", "size"],
                   help="grouping mode (default: category)")
    p.add_argument("--apply", action="store_true",
                   help="actually move files (default is a dry-run plan)")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--undo", action="store_true", help="undo the last --apply using its manifest")
    p.add_argument("--recursive", action="store_true", help="include files in subfolders")
    p.add_argument("--include-hidden", action="store_true", help="include dotfiles")
    p.add_argument("--min-age-hours", type=float, default=0.0,
                   help="only move files at least this many hours old")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.undo:
            restored = undo(args.folder)
            for dest, src in restored:
                print(f"{dest} -> {src}")
            print(f"Undid {len(restored)} move(s).")
            return 0
        moves = plan(args.folder, mode=args.by, recursive=args.recursive,
                     include_hidden=args.include_hidden,
                     min_age=args.min_age_hours * 3600)
    except (NotADirectoryError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if not moves:
        print("Nothing to move.")
        return 0
    performed = apply_plan(args.folder, moves, dry_run=not args.apply)
    for src, dest in performed:
        print(f"{src} -> {dest}")
    if args.apply:
        print(f"Moved {len(performed)} file(s). Manifest: {MANIFEST_NAME} (undo with --undo)")
    else:
        print(f"Dry run: {len(performed)} file(s) would move. Re-run with --apply to do it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
