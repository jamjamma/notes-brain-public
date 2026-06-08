"""Rebuild library/INDEX.md from the current 04_archive contents. Groups notes
by type with counts, lists flagship notes (recipe, business_idea, thought) in
full as wikilinks, and summarizes the high-volume cleaned types with a count
plus a folder pointer so the index stays scannable.

Usage:
    python3 library/build_index.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "_config" / "lib"))
import notes_lib as nl  # noqa: E402

ARCHIVE = PROJECT / "04_archive"
INDEX = PROJECT / "library" / "INDEX.md"

# Flagship types get a full listing; bulk cleaned types get a count + pointer.
FLAGSHIP = ["recipe", "business_idea", "thought"]
BULK = ["schedule", "shopping", "work", "reference", "personal"]


def title_of(path: Path) -> str:
    fm, _ = nl.split_frontmatter(path.read_text(encoding="utf-8", errors="replace"))
    return fm.get("title", path.stem)


def notes_in(note_type: str) -> list[Path]:
    d = ARCHIVE / note_type
    if not d.exists():
        return []
    return sorted(p for p in d.glob("*.md") if not p.name.startswith("_"))


def main() -> None:
    lines = [
        "# notes-brain library index",
        "",
        "Master index of archived notes, generated from `04_archive/` by "
        "`build_index.py`. Flagship types are listed in full; high-volume "
        "cleaned types show a count and a folder pointer. This plus "
        "`themes.md` is what `/ask-notes` reads.",
        "",
    ]
    total = 0

    for t in FLAGSHIP:
        ns = notes_in(t)
        total += len(ns)
        lines.append(f"## {t} ({len(ns)})")
        for p in ns:
            lines.append(f"- [[{p.stem}]] {title_of(p)}")
        lines.append("")

    for t in BULK:
        ns = notes_in(t)
        total += len(ns)
        lines.append(f"## {t} ({len(ns)})")
        lines.append(f"Browse `04_archive/{t}/`. "
                     + ("See also `_all_items.md` (deduped master). "
                        if t == "shopping" else ""))
        lines.append("")

    lines.insert(4, f"Total archived: {total} notes.\n")
    INDEX.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rebuilt {INDEX.relative_to(PROJECT)}: {total} notes indexed.")


if __name__ == "__main__":
    main()
