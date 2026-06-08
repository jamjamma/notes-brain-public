"""Deterministic clean handler for the non-flagship note types (schedule,
shopping, work, reference, personal, misc-clean). No API cost: it cleans,
titles, tags lightly, and archives each note into 04_archive/<type>/.

The flagship types (recipe, business_idea, thought) are handled separately by
the LLM batch processor, because their value is in distillation, not cleanup.

Usage:
    python3 03_handlers/clean_handler.py schedule
    python3 03_handlers/clean_handler.py --all      # every non-flagship type
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "_config" / "lib"))
import notes_lib as nl  # noqa: E402

HANDLERS = PROJECT / "03_handlers"
ARCHIVE = PROJECT / "04_archive"

# misc is deliberately excluded: it is the tie-break queue (genuine conflicts),
# resolved to a real type by the LLM tie-break, not cleaned in place here.
DETERMINISTIC_TYPES = ["schedule", "shopping", "work", "reference", "personal"]
FLAGSHIP_TYPES = {"recipe", "business_idea", "thought"}

# Tiny per-type keyword -> tag map. Light touch: rich tagging is the LLM
# handlers' job; here we just add an obvious tag or two when present.
TAG_HINTS = {
    "work": [("interview", "interview"), ("case", "casework"), ("cover letter", "cover-letter"),
             ("cv", "cv"), ("application", "application"), ("consulting", "consulting")],
    "reference": [("address", "address"), ("road", "address"), ("jalan", "address"),
                  ("wifi", "wifi"), ("password", "credentials"), ("flight", "travel"),
                  ("booking", "travel")],
    "schedule": [("itinerary", "itinerary"), ("to do", "todo"), ("todo", "todo"),
                 ("trip", "travel"), ("flight", "travel")],
    "shopping": [("grocery", "groceries"), ("groceries", "groceries")],
    "personal": [("packing", "packing"), ("gift", "gift"), ("card", "card")],
}


def derive_tags(note_type: str, low: str) -> list[str]:
    tags = [note_type]
    for needle, tag in TAG_HINTS.get(note_type, []):
        if needle in low and tag not in tags:
            tags.append(tag)
    return tags


def archive_one(src: Path, note_type: str) -> tuple[str, str]:
    """Clean and archive a single note. Returns (slug, title)."""
    raw = src.read_text(encoding="utf-8", errors="replace")
    fm, body = nl.split_frontmatter(raw)
    body = nl.scrub_secrets(nl.normalize_text(body))
    title = nl.first_title(body, fm.get("title", src.stem)).replace('"', "'")
    slug = nl.slugify(src.stem)
    src_date = fm.get("source_date", "")
    tags = derive_tags(note_type, body.lower())

    out_dir = ARCHIVE / note_type
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{slug}.md"
    n = 1
    while out.exists():
        n += 1
        out = out_dir / f"{slug}-{n}.md"

    front = (
        "---\n"
        f'title: "{title}"\n'
        f"type: {note_type}\n"
        f"tags: [{', '.join(tags)}]\n"
        f"source_date: {src_date}\n"
        "source: apple-notes\n"
        "links: []\n"
        "---\n\n"
    )
    # body already starts with a heading from the original; keep it
    out.write_text(front + body.strip() + "\n", encoding="utf-8")
    return out.stem, title


def first_line_summary(body: str, limit: int = 60) -> str:
    text = re.sub(r"\s+", " ", body.replace("#", "")).strip()
    return (text[:limit] + "...") if len(text) > limit else text


def run_type(note_type: str) -> list[tuple[str, str, str]]:
    """Process one type's queue. Returns index rows (slug, title, summary)."""
    queue = HANDLERS / note_type / "queue.txt"
    if not queue.exists():
        print(f"  {note_type}: no queue, skipping")
        return []
    # Idempotent rebuild: wipe this type's archive so re-runs do not pile up
    # -2/-3 duplicate slugs. Within a single run, archive_one still appends a
    # suffix for genuinely distinct notes that share a slug.
    out_dir = ARCHIVE / note_type
    if out_dir.exists():
        for f in out_dir.glob("*.md"):
            f.unlink()
    paths = [p for p in queue.read_text().splitlines() if p.strip()]
    rows: list[tuple[str, str, str]] = []
    for rel in paths:
        src = PROJECT / rel
        if not src.exists():
            continue
        slug, title = archive_one(src, note_type)
        _, body = nl.split_frontmatter(src.read_text(encoding="utf-8", errors="replace"))
        rows.append((slug, title, first_line_summary(body)))
    print(f"  {note_type}: archived {len(rows)}")

    # shopping gets a deduped master item list across all its notes
    if note_type == "shopping":
        build_shopping_master(paths)
    return rows


def _clean_item(line: str) -> str:
    """Reduce a raw line to a bare item, or '' if it is not item-like."""
    it = re.sub(r"<[^>]+>", "", line)                 # drop html tags (<u> etc)
    it = re.sub(r"^(\s*[-*•]\s*)+(\[.?\]\s*)?|^#+\s*", "", it).strip()  # repeated bullets
    it = it.strip("*_").strip()                       # markdown emphasis residue
    low = it.lower()
    if not it or len(it) > 32:
        return ""
    if re.search(r"\d+/\d+", it):                     # date fragments (10/30)
        return ""
    if low.startswith(("to buy", "shopping", "http")):
        return ""
    if re.match(r"^\d+[.)]", it):                      # numbered step, not an item
        return ""
    if ":" in it or it.endswith((".", "?", "!")):     # labels / sentences
        return ""
    if len(it.split()) > 4:                            # items are short phrases
        return ""
    digits = sum(c.isdigit() for c in it)
    if digits / max(len(it), 1) > 0.4:                 # codes / numbers
        return ""
    return it


def build_shopping_master(paths: list[str]) -> None:
    items: dict[str, None] = {}
    for rel in paths:
        src = PROJECT / rel
        if not src.exists():
            continue
        _, body = nl.split_frontmatter(src.read_text(encoding="utf-8", errors="replace"))
        for line in body.splitlines():
            it = _clean_item(line)
            if it:
                items.setdefault(it, None)
    master = ARCHIVE / "shopping" / "_all_items.md"
    master.write_text(
        "---\ntitle: \"All shopping items (deduped)\"\ntype: shopping\n"
        "tags: [shopping, master-list]\nsource: apple-notes\n---\n\n"
        "# All shopping items (deduped)\n\n"
        "Every distinct item across all archived shopping lists. A pantry of\n"
        "things you have wanted to buy at some point.\n\n"
        + "\n".join(f"- {it}" for it in sorted(items)) + "\n",
        encoding="utf-8",
    )
    print(f"  shopping: built _all_items.md ({len(items)} unique items)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("type", nargs="?", help="note type to process")
    ap.add_argument("--all", action="store_true", help="all deterministic types")
    args = ap.parse_args()

    types = DETERMINISTIC_TYPES if args.all else ([args.type] if args.type else [])
    if not types:
        ap.error("give a type or --all")
    if set(types) & FLAGSHIP_TYPES:
        ap.error("flagship types are handled by the LLM batch processor, not this")

    all_rows: dict[str, list[tuple[str, str, str]]] = {}
    for t in types:
        all_rows[t] = run_type(t)
    total = sum(len(v) for v in all_rows.values())
    print(f"Archived {total} notes across {len(types)} deterministic handler(s).")


if __name__ == "__main__":
    main()
