"""Incremental exporter: pull new and changed notes out of Apple Notes into
00_inbox/incoming/, converting HTML to markdown and scrubbing secrets.

Two-pass, because bulk-fetching every note's body in one Apple Event errors on
large libraries (-1741):
  Pass 1  dump_meta.applescript  -> id + ISO mod-date + name for ALL notes (fast)
  Pass 2  dump_body.applescript  -> one note's body, only for changed notes

Incremental by note id + ISO modification date, tracked in state.json, so each
run only fetches and writes notes that are new or changed since last time.
Secrets are scrubbed before anything is written, so the inbox (and git) never
hold a live credential.

Usage:
    python3 _config/exporter/export_notes.py            # export new/changed
    python3 _config/exporter/export_notes.py --init     # mark all current notes
                                                        # as known, fetch no bodies
    python3 _config/exporter/export_notes.py --dry-run  # report, write nothing
    python3 _config/exporter/export_notes.py --limit 5  # cap bodies fetched
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
PROJECT = HERE.parents[2]
sys.path.insert(0, str(PROJECT / "_config" / "lib"))
import notes_lib as nl  # noqa: E402

META_SCRIPT = HERE.parent / "dump_meta.applescript"
BODY_SCRIPT = HERE.parent / "dump_body.applescript"
STATE = HERE.parent / "state.json"
INCOMING = PROJECT / "00_inbox" / "incoming"
QUEUE = PROJECT / "00_inbox" / "queue.txt"


def osascript(args: list[str], timeout: int = 120) -> str:
    proc = subprocess.run(["osascript", *args], capture_output=True,
                          text=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip()[:300])
    return proc.stdout


def fetch_meta() -> list[dict[str, str]]:
    """Pass 1: id, ISO mod-date, name for every note."""
    out = osascript([str(META_SCRIPT)])
    notes = []
    for line in out.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t", 2)
        if len(parts) == 3:
            notes.append({"id": parts[0], "mod": parts[1], "name": parts[2]})
    return notes


def fetch_body(note_id: str) -> str:
    """Pass 2: one note's HTML body."""
    return osascript([str(BODY_SCRIPT), note_id])


def load_state() -> dict[str, str]:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {}


def write_note(rec: dict[str, str], body_md: str) -> str:
    title = (rec["name"] or nl.first_title(body_md)).replace('"', "'")
    slug = nl.slugify(rec["name"] or title)
    front = (
        "---\n"
        f'title: "{title}"\n'
        "source: apple-notes\n"
        f"source_date: {rec['mod']}\n"
        f"note_id: {rec['id']}\n"
        "---\n\n"
    )
    INCOMING.mkdir(parents=True, exist_ok=True)
    out = INCOMING / f"{slug}.md"
    n = 1
    while out.exists():
        n += 1
        out = INCOMING / f"{slug}-{n}.md"
    out.write_text(front + body_md + "\n", encoding="utf-8")
    return out.relative_to(PROJECT).as_posix()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--init", action="store_true",
                    help="record all current notes as known, fetch no bodies")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    meta = fetch_meta()
    state = load_state()
    changed = [r for r in meta if state.get(r["id"]) != r["mod"]]

    if args.init:
        new_state = {r["id"]: r["mod"] for r in meta}
        if not args.dry_run:
            STATE.write_text(json.dumps(new_state, ensure_ascii=False, indent=0),
                             encoding="utf-8")
        print(f"Init: recorded {len(new_state)} notes as known "
              f"(the seed already covers them). No bodies fetched.")
        return

    if args.limit:
        changed = changed[:args.limit]
    print(f"Scanned {len(meta)} notes, {len(changed)} new/changed.")
    if args.dry_run:
        for r in changed[:20]:
            print(f"  would export: {r['name'][:50]} ({r['mod']})")
        return

    new_queue, secrets, done = [], 0, 0
    for r in changed:
        try:
            body_md = nl.html_to_markdown(fetch_body(r["id"]))
        except RuntimeError as e:
            print(f"  body fetch failed for {r['name'][:40]}: {e}")
            continue
        if nl.contains_secret(body_md):
            secrets += 1
        body_md = nl.scrub_secrets(body_md)
        new_queue.append(write_note(r, body_md))
        state[r["id"]] = r["mod"]
        done += 1

    if new_queue:
        with QUEUE.open("a", encoding="utf-8") as f:
            f.write("\n".join(new_queue) + "\n")
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"Exported {done} notes to 00_inbox/incoming/.")
    if secrets:
        print(f"Scrubbed credential-shaped strings in {secrets} note(s) before writing.")


if __name__ == "__main__":
    main()
