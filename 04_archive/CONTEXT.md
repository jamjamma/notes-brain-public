# 04_archive — Stage Contract

The canonical store: cleaned, structured, deduped notes, organized by type.
This is what `/ask-notes` and `/notes-digest` read. Downstream of every
handler; it holds finished notes, not work-in-progress.

## Inputs

- Structured notes written by handlers, one per type subfolder
  (`04_archive/recipe/`, `04_archive/business_idea/`, ...).

## Process

- Notes arrive already structured and frontmattered. This stage does not
  transform content; it is the resting place plus the indexing surface.
- Each new note triggers an index update in `library/INDEX.md`.

## Outputs

- Per-type folders of canonical notes.
- The substrate for retrieval (`/ask-notes`) and resurfacing (`/notes-digest`).

## Frontmatter contract (every archived note)

```yaml
---
title: <human-meaningful title>
type: misc
tags: [<3-8 lowercase-hyphenated>]
source_date: <YYYY-MM-DD note modification date>
source: apple-notes
links: [<wikilinks to related archived notes>]
---
```

## Invariants

- Archived notes are the source of truth for retrieval. Reprocessing a note
  replaces its archive entry; it never leaves two copies.
- No secrets, ever (scrubbed upstream at export).
