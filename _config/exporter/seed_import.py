"""One-time seed import: copy the existing iCloud 'Notes Organized' corpus
into 00_inbox/seed/, attaching frontmatter (title, weak_label = folder of
origin, source_date) and scrubbing secrets as a backstop.

Read-only on the iCloud source. Writes only into the project.

Usage:
    python3 _config/exporter/seed_import.py
"""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
PROJECT = HERE.parents[2]
sys.path.insert(0, str(PROJECT / "_config" / "lib"))
import notes_lib as nl  # noqa: E402

SOURCE = Path(os.path.expanduser(
    "~/Library/Mobile Documents/com~apple~CloudDocs/Notes Organized"
))
DEST = PROJECT / "00_inbox" / "seed"
QUEUE = PROJECT / "00_inbox" / "queue.txt"

# Folders in the source that are real categories (skip stray files/scripts).
CATEGORIES = {
    "business_ideas": "business_idea",
    "philosophy_and_thoughts": "thought",
    "schedules": "schedule",
    "shopping": "shopping",
    "recipes_and_food": "recipe",
    "work_and_career": "work",
    "personal": "personal",
    "reference_and_codes": "reference",
    "misc": "misc",
}


def first_title(body, fallback):
    for line in body.splitlines():
        s = line.strip().lstrip("#").strip()
        if s:
            return s
    return fallback


def main():
    if not SOURCE.exists():
        sys.exit(f"Source corpus not found: {SOURCE}")
    DEST.mkdir(parents=True, exist_ok=True)
    queue_lines = []
    counts = {}
    secrets_found = 0

    for folder, note_type in CATEGORIES.items():
        src_dir = SOURCE / folder
        if not src_dir.exists():
            continue
        out_dir = DEST / note_type
        out_dir.mkdir(parents=True, exist_ok=True)
        for md in sorted(src_dir.rglob("*.md")):
            raw = md.read_text(encoding="utf-8", errors="replace")
            if nl.contains_secret(raw):
                secrets_found += 1
            body = nl.scrub_secrets(nl.normalize_text(raw))
            mtime = datetime.fromtimestamp(
                md.stat().st_mtime, tz=timezone.utc
            ).strftime("%Y-%m-%d")
            title = first_title(body, md.stem).replace('"', "'")
            slug = nl.slugify(md.stem)
            front = (
                "---\n"
                f'title: "{title}"\n'
                f"weak_label: {note_type}\n"
                f"source: apple-notes-seed\n"
                f"source_date: {mtime}\n"
                f"origin_folder: {folder}\n"
                "---\n\n"
            )
            out_path = out_dir / f"{slug}.md"
            # avoid collisions from duplicate slugs
            n = 1
            while out_path.exists():
                n += 1
                out_path = out_dir / f"{slug}-{n}.md"
            out_path.write_text(front + body + "\n", encoding="utf-8")
            rel = out_path.relative_to(PROJECT).as_posix()
            queue_lines.append(rel)
            counts[note_type] = counts.get(note_type, 0) + 1

    QUEUE.write_text("\n".join(queue_lines) + "\n", encoding="utf-8")
    total = sum(counts.values())
    print(f"Seeded {total} notes into {DEST.relative_to(PROJECT)}")
    for t in sorted(counts):
        print(f"  {t:14s} {counts[t]}")
    print(f"Queue written: {QUEUE.relative_to(PROJECT)} ({total} entries)")
    print(f"Secret-shaped strings scrubbed in {secrets_found} note(s).")


if __name__ == "__main__":
    main()
