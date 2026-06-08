"""Reconcile archived notes to their true type. The flagship processor writes
each note to the folder of its QUEUE, but a handler may correctly re-type a
note (a restaurant wish-list that was misrouted to the recipe queue gets
type: reference). This pass moves every archived note into the folder matching
its frontmatter type, normalizing any non-vocabulary type the model improvised.

Usage:
    python3 03_handlers/reconcile_types.py            # apply
    python3 03_handlers/reconcile_types.py --dry-run
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "_config" / "lib"))
import notes_lib as nl  # noqa: E402

ARCHIVE = PROJECT / "04_archive"
VALID = {"recipe", "business_idea", "thought", "schedule",
         "shopping", "work", "reference", "personal", "misc"}

# Map types the model improvised onto the fixed vocabulary.
REMAP = {
    "restaurant-wishlist": "reference",
    "restaurant": "reference",
    "shopping-list": "shopping",
    "note": "personal",
    "todo": "schedule",
    "to-do": "schedule",
    "": "misc",
}


def canonical(t: str) -> str:
    t = t.strip().strip('"').lower()
    if t in VALID:
        return t
    return REMAP.get(t, "misc")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    moves: list[tuple[Path, str, str]] = []
    for f in ARCHIVE.rglob("*.md"):
        folder = f.parent.name
        # Only reconcile real notes that live in a valid-type subfolder. Skip
        # infra files (CONTEXT.md, _all_items.md) and anything at the root.
        if f.name.startswith("_") or f.name == "CONTEXT.md" or folder not in VALID:
            continue
        fm, _ = nl.split_frontmatter(f.read_text(encoding="utf-8", errors="replace"))
        true_type = canonical(fm.get("type", folder))
        if true_type != folder:
            moves.append((f, folder, true_type))

    for f, folder, true_type in moves:
        print(f"  {folder}/{f.name} -> {true_type}/")
        if args.dry_run:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        # normalize the frontmatter type line to the canonical value
        text = re.sub(r"^type:.*$", f"type: {true_type}", text, count=1, flags=re.MULTILINE)
        dest_dir = ARCHIVE / true_type
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / f.name
        n = 1
        while dest.exists():
            n += 1
            dest = dest_dir / f"{f.stem}-{n}.md"
        dest.write_text(text, encoding="utf-8")
        f.unlink()

    print(f"{'Would move' if args.dry_run else 'Moved'} {len(moves)} misfiled note(s).")


if __name__ == "__main__":
    main()
