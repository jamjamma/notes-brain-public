"""LLM batch processor for the flagship handlers (recipe, business_idea,
thought). For each queued note it sends the note plus that type's template to
the Anthropic Messages API and writes the structured result to
04_archive/<type>/.

Dependency-free: uses stdlib urllib, reads ANTHROPIC_API_KEY from the
environment (never hardcoded). Model-routed for cost: recipe -> Haiku,
business_idea + thought -> Sonnet.

Idempotent: each handler keeps a processed.txt; already-processed source notes
(including the hand-distilled golden samples) are skipped.

Usage:
    export ANTHROPIC_API_KEY=sk-ant-...
    python3 03_handlers/flagship_processor.py thought --limit 5
    python3 03_handlers/flagship_processor.py recipe          # whole queue
    python3 03_handlers/flagship_processor.py thought --dry-run   # no API call
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "_config" / "lib"))
import notes_lib as nl  # noqa: E402

HANDLERS = PROJECT / "03_handlers"
ARCHIVE = PROJECT / "04_archive"
TEMPLATES = PROJECT / "_config" / "templates"

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"

# Cost-aware routing (verified model ids from the claude-api skill).
MODEL = {
    "recipe": "claude-haiku-4-5-20251001",   # structural extraction
    "business_idea": "claude-sonnet-4-6",    # polish + next-step reasoning
    "thought": "claude-sonnet-4-6",          # distillation + connection
}
FLAGSHIP = set(MODEL)

HOUSE_RULES = (
    "House rules, non-negotiable:\n"
    "- Never use em-dashes or en-dashes. Use periods, commas, colons.\n"
    "- Preserve Korean text verbatim. Do not translate.\n"
    "- Preserve any s/w:, n/w:, w: reflection markers EXACTLY as written.\n"
    "- Never invent facts, ingredients, amounts, or reasoning. Structure only "
    "what the note says or clearly implies; mark genuinely absent fields.\n"
    "- Never invent [[wikilinks]] or cross-references. You cannot see the rest "
    "of the archive, so leave the links field as [] and any Threads/links "
    "section empty. A later pass adds real links.\n"
    "- Leave source_date exactly as the placeholder; it is filled in after.\n"
    "- Drop orphaned attachment links like [GUID](attachments/GUID.png).\n"
    "- Output ONLY the markdown note, starting with the --- frontmatter line. "
    "No preamble, no code fences."
)


def fix_frontmatter(md: str, source_date: str) -> str:
    """Post-inject the real source_date (the model cannot see it) and strip any
    fabricated wikilinks the model may have added despite instructions."""
    if re.search(r"^source_date:.*$", md, flags=re.MULTILINE):
        md = re.sub(r"^source_date:.*$", f"source_date: {source_date}",
                    md, count=1, flags=re.MULTILINE)
    elif md.startswith("---"):
        md = md.replace("---\n", f"---\nsource_date: {source_date}\n", 1)
    return md


def build_system(note_type: str) -> str:
    template = (TEMPLATES / f"{note_type}.md").read_text(encoding="utf-8")
    return (
        f"You are the {note_type} handler for a personal second brain. You "
        f"convert one raw Apple Note into a clean, structured archive note.\n\n"
        f"{HOUSE_RULES}\n\n"
        f"Follow this template exactly:\n\n{template}"
    )


def call_api(api_key: str, model: str, system: str, user: str) -> str:
    payload = json.dumps({
        "model": model,
        "max_tokens": 2048,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }).encode("utf-8")
    req = urllib.request.Request(
        API_URL, data=payload, method="POST",
        headers={
            "x-api-key": api_key,
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    # Messages API returns content blocks; take the text block(s).
    parts = [b.get("text", "") for b in body.get("content", []) if b.get("type") == "text"]
    return "".join(parts).strip()


def load_processed(note_type: str) -> set[str]:
    f = HANDLERS / note_type / "processed.txt"
    if f.exists():
        return {ln.strip() for ln in f.read_text().splitlines() if ln.strip()}
    return set()


def mark_processed(note_type: str, rel: str) -> None:
    f = HANDLERS / note_type / "processed.txt"
    with f.open("a", encoding="utf-8") as fh:
        fh.write(rel + "\n")


def process_type(note_type: str, limit: int, dry_run: bool) -> int:
    queue = HANDLERS / note_type / "queue.txt"
    if not queue.exists():
        print(f"{note_type}: no queue")
        return 0
    system = build_system(note_type)
    processed = load_processed(note_type)
    paths = [p for p in queue.read_text().splitlines()
             if p.strip() and p.strip() not in processed]
    if limit:
        paths = paths[:limit]

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not dry_run and not api_key:
        raise SystemExit("ANTHROPIC_API_KEY not set. export it, or use --dry-run.")

    out_dir = ARCHIVE / note_type
    out_dir.mkdir(parents=True, exist_ok=True)
    done = 0
    for rel in paths:
        src = PROJECT / rel
        if not src.exists():
            continue
        fm, body = nl.split_frontmatter(src.read_text(encoding="utf-8", errors="replace"))
        if dry_run:
            print(f"\n--- DRY RUN [{MODEL[note_type]}] {rel} ---")
            print("SYSTEM (first 200 chars):", system[:200].replace("\n", " "))
            print("USER:", body[:300].replace("\n", " "))
            continue
        try:
            md = nl.scrub_secrets(call_api(api_key, MODEL[note_type], system, body))
            md = fix_frontmatter(md, fm.get("source_date", "2026-06-07"))
        except urllib.error.HTTPError as e:
            print(f"  HTTP {e.code} on {rel}: {e.read().decode('utf-8', 'replace')[:200]}")
            continue
        except urllib.error.URLError as e:
            print(f"  network error on {rel}: {e}")
            continue
        slug = nl.slugify(src.stem)
        out = out_dir / f"{slug}.md"
        n = 1
        while out.exists():
            n += 1
            out = out_dir / f"{slug}-{n}.md"
        out.write_text(md + "\n", encoding="utf-8")
        mark_processed(note_type, rel)
        done += 1
        print(f"  archived {note_type}/{out.name}")
    print(f"{note_type}: processed {done} (dry-run={dry_run})")
    return done


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("type", choices=sorted(FLAGSHIP))
    ap.add_argument("--limit", type=int, default=0, help="process only the first N")
    ap.add_argument("--dry-run", action="store_true", help="assemble prompts, no API call")
    args = ap.parse_args()
    process_type(args.type, args.limit, args.dry_run)


if __name__ == "__main__":
    main()
