# notes-brain

A personal-notes second brain. It pulls notes out of Apple Notes,
classifies each one by type, routes it to a type-specific handler that
cleans and structures it, and files the result into a searchable,
deduped archive. Modeled on the sibling `second-brain` project, but for
personal Apple Notes rather than web captures.

The one idea that organizes everything: a recipe, a business idea, a
fleeting thought, and a shopping list share nothing but the accident of
living in Apple Notes. So they must not share one sorting rule. A
**router** recognizes the type, then each type gets its **own
high-quality handler**.

## Pipeline

```
00_inbox  ->  01_classify  ->  02_route  ->  03_handlers/<type>  ->  04_archive + library/INDEX
```

- `00_inbox/` raw notes land here (from the exporter or the seed import). `queue.txt` lists unprocessed notes.
- `01_classify/` decides `{type, confidence, reason}` per note. Cheap heuristics first, LLM only for low-confidence. Replaces the old `categorize_notes.py`.
- `02_route/` pure dispatch: send each classified note to its handler. No content logic.
- `03_handlers/<type>/` the per-type value. Each handler has a template in `_config/templates/` and a quality gate.
- `04_archive/` cleaned, frontmattered, deduped canonical notes, organized by type.
- `library/INDEX.md` master + per-type indexes for retrieval.

## Commands (specs in `_config/commands/`)

- `/process-notes` drains `00_inbox/queue.txt`, runs classify -> route -> handler -> archive -> index for each note.
- `/ask-notes` queries the archive ("what did I think about X", "find my pasta recipe").
- `/notes-digest` resurfaces what is actionable: upcoming schedule items, an idea to revisit, stale shopping lists.

## Ingestion

`_config/exporter/` reads Apple Notes via AppleScript (`osascript`), converts
the HTML body to markdown, scrubs secrets, and writes new/changed notes into
`00_inbox/`. Incremental by note modification date. See `_config/exporter/README.md`.

## House rules for this project

- **No em-dashes or en-dashes** in any generated output. Use periods, commas, colons.
- **Bilingual**: notes mix English and Korean. Preserve Korean verbatim; never translate unless asked.
- **Preserve reflection markers**: lines beginning `s/w:`, `n/w:`, `w:` (what / so-what / now-what) are kept verbatim. Never rewrite or drop them.
- **Secrets never enter git**: the exporter scrubs `sk-ant-`, `sk-`, and token-shaped strings to `[REDACTED-SECRET]`. If you ever see a live key in a note, flag it and recommend rotation.
- **Immutability**: handlers produce new files in `04_archive/`; they do not mutate `00_inbox/` originals.
- **Verify, do not guess**: confirm a note's real type from its content before routing; low confidence goes to the `misc` review bucket, not a guess.

## Layout

```
notes-brain/
  CLAUDE.md          # this file (L0)
  CONTEXT.md         # task router (L1)
  JOURNAL.md         # how this project evolved + lessons
  00_inbox/  01_classify/  02_route/  03_handlers/  04_archive/  library/
  _config/
    commands/        # /process-notes, /ask-notes, /notes-digest specs
    exporter/        # Apple Notes -> markdown ingestion
    templates/       # one structured-output template per handler type
    lib/             # html2md + secret-scrub helpers
```
