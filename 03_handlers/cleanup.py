"""Reversible archive cleanup. Quarantines low-value notes into 04_archive/
_trash/ (preserving their type subfolder) instead of deleting, so you can
review them in Obsidian, restore keepers, and purge only when satisfied.

Body length is measured after stripping frontmatter, headings, and list
markers, so a note's real text content is what counts, not its formatting.

Usage:
    python3 03_handlers/cleanup.py --quarantine --max-chars 25
    python3 03_handlers/cleanup.py --quarantine --max-chars 25 --exclude reference
    python3 03_handlers/cleanup.py --restore <slug>     # bring one note back
    python3 03_handlers/cleanup.py --restore-all        # bring everything back
    python3 03_handlers/cleanup.py --purge              # hard-delete _trash (final)
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "_config" / "lib"))
import notes_lib as nl  # noqa: E402

ARCHIVE = PROJECT / "04_archive"
TRASH = ARCHIVE / "_trash"


def body_text(p: Path) -> str:
    _, b = nl.split_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
    lines = [re.sub(r"^\s*(#+|[-*]|\d+[.)])\s*", "", l).strip() for l in b.splitlines()]
    return " ".join(l for l in lines if l)


def archived_notes() -> list[Path]:
    return [p for p in ARCHIVE.rglob("*.md")
            if not p.name.startswith("_")
            and p.name != "CONTEXT.md"
            and TRASH not in p.parents]


def quarantine(max_chars: int, exclude: set[str]) -> None:
    moved: dict[str, int] = {}
    for p in archived_notes():
        if p.parent.name in exclude:
            continue
        if len(body_text(p)) < max_chars:
            dest = TRASH / p.parent.name / p.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), str(dest))
            moved[p.parent.name] = moved.get(p.parent.name, 0) + 1
    total = sum(moved.values())
    print(f"Quarantined {total} notes to 04_archive/_trash/ (reversible):")
    for t in sorted(moved):
        print(f"  {t:14s} {moved[t]}")
    print("\nReview them in Obsidian under _trash/. Restore keepers with "
          "--restore <slug> or --restore-all; purge for good with --purge.")


def restore_all() -> None:
    if not TRASH.exists():
        print("nothing in _trash")
        return
    n = 0
    for p in TRASH.rglob("*.md"):
        dest = ARCHIVE / p.parent.name / p.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(dest))
        n += 1
    shutil.rmtree(TRASH, ignore_errors=True)
    print(f"Restored {n} notes from _trash.")


def restore_one(slug: str) -> None:
    hits = list(TRASH.rglob(f"{slug}.md")) if TRASH.exists() else []
    if not hits:
        print(f"no _trash note matching {slug!r}")
        return
    for p in hits:
        dest = ARCHIVE / p.parent.name / p.name
        shutil.move(str(p), str(dest))
        print(f"restored {dest.relative_to(ARCHIVE)}")


def purge() -> None:
    if not TRASH.exists():
        print("nothing to purge")
        return
    n = len(list(TRASH.rglob("*.md")))
    shutil.rmtree(TRASH)
    print(f"Purged {n} notes from _trash permanently (still recoverable via git).")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quarantine", action="store_true")
    ap.add_argument("--max-chars", type=int, default=25)
    ap.add_argument("--exclude", default="", help="comma-separated types to skip")
    ap.add_argument("--restore", metavar="SLUG")
    ap.add_argument("--restore-all", action="store_true")
    ap.add_argument("--purge", action="store_true")
    args = ap.parse_args()

    if args.quarantine:
        quarantine(args.max_chars, {t.strip() for t in args.exclude.split(",") if t.strip()})
    elif args.restore_all:
        restore_all()
    elif args.restore:
        restore_one(args.restore)
    elif args.purge:
        purge()
    else:
        ap.error("pick one: --quarantine / --restore SLUG / --restore-all / --purge")


if __name__ == "__main__":
    main()
