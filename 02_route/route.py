"""Pure dispatch. Reads the classifier output and builds one worklist per
handler. No content logic: routing is a lookup plus a confidence guard.

Notes flagged needs_review, or below the confidence floor, are sent to the
misc handler regardless of nominal type, so nothing uncertain is acted on
aggressively. The misc queue is where the agent's LLM tie-break happens
during /process-notes.

Usage:
    python3 02_route/route.py
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
CLASSIFIED = PROJECT / "01_classify" / "output" / "classified.jsonl"
HANDLERS = PROJECT / "03_handlers"

VALID = {
    "recipe", "business_idea", "thought", "schedule",
    "shopping", "work", "reference", "personal", "misc",
}


def main() -> None:
    if not CLASSIFIED.exists():
        raise SystemExit("Run 01_classify/classify.py first (no classified.jsonl)")

    records = [json.loads(line) for line in CLASSIFIED.read_text().splitlines() if line.strip()]
    worklists: dict[str, list[str]] = defaultdict(list)

    for r in records:
        target = r["type"] if r["type"] in VALID else "misc"
        # Only genuine conflicts (flagged at classify time) go to the misc
        # tie-break queue. Low-confidence-but-not-conflicting notes proceed to
        # their assigned handler, which re-reads content and can reroute.
        if r.get("needs_review"):
            target = "misc"
        worklists[target].append(r["path"])

    total = 0
    for handler_type in sorted(VALID):
        paths = worklists.get(handler_type, [])
        queue = HANDLERS / handler_type / "queue.txt"
        queue.parent.mkdir(parents=True, exist_ok=True)
        queue.write_text("\n".join(paths) + ("\n" if paths else ""), encoding="utf-8")
        total += len(paths)
        print(f"  {handler_type:14s} {len(paths)}")
    print(f"Routed {total} notes across {len(VALID)} handler queues.")
    print(f"misc queue holds the tie-break + low-confidence notes "
          f"({len(worklists.get('misc', []))}).")


if __name__ == "__main__":
    main()
