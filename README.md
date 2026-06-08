# notes-brain

A personal second brain built on top of Apple Notes. Notes are exported from
Apple Notes via AppleScript, classified by type using a heuristic scorer with
an LLM tie-break only for the ambiguous tail, routed to a per-type handler
that cleans and structures them, and filed into a deduped, indexed archive.

**Stack:** Python 3, macOS (exporter) / cross-platform (pipeline). No framework
dependencies for the classify and route stages.

---

## The organizing idea

A recipe, a business idea, a fleeting thought, and a shopping list share nothing
but the accident of living in Apple Notes. They must not share one sorting rule.
A router recognizes the type, then each type gets its own high-quality handler.

```
00_inbox  ->  01_classify  ->  02_route  ->  03_handlers/<type>  ->  04_archive + library/INDEX
```

| Stage | What it does |
|-------|-------------|
| `00_inbox` | Raw exported notes land here. `queue.txt` lists unprocessed notes. |
| `01_classify` | Scores each note against per-type signals, emits `{type, confidence, reason}`. |
| `02_route` | Pure dispatch: maps each classification to a handler queue. No content logic. |
| `03_handlers/<type>` | Per-type value: clean, structure, distill, and quality-gate each note. |
| `04_archive` | Canonical, frontmattered, deduped notes organized by type. |
| `library/INDEX.md` | Master and per-type indexes for retrieval. |

---

## Classification: heuristics first, LLM only for the tail

`01_classify/classify.py` implements the regex-vs-LLM doctrine: run cheap,
deterministic scorers on every note; call the LLM only on the notes that are
genuinely ambiguous.

Each note type has its own content scorer. Examples:

- **recipe**: quantity-unit regex (`3/4 cup`, `100g`, `1 tsp`) plus cooking
  verb vocabulary, including Korean culinary terms (`볶`, `끓`, `재료`).
- **schedule**: dated day-header regex (`14 Mon`), itinerary-line pattern
  (`M -`, `E -`), and time expressions.
- **shopping**: title keyword match (`to buy`, `장보기`) plus grocery noun list.
- **thought**: reflection-marker lines (`s/w:`, `n/w:`), philosophy vocabulary,
  and first-person reflective prose.
- **work**: firm/role vocabulary (consulting, case study, cover letter).
- **reference**: digit-heavy blocks, credential keywords (wifi, pin, account
  number), and UK postcode pattern.

The folder of origin in Apple Notes is used as a weak-label prior. When a
note's content scorer and its folder agree, confidence is high and the
heuristic is accepted. When they conflict, or when the content signal is
ambiguous, the note is flagged for an LLM tie-break. Notes that remain
unclear after that go to the `misc` review bucket, not a silent guess.

On the real corpus (1,147 notes), 7.8% went to review, 93% were settled by the
heuristic pass at high or medium confidence.

---

## Note types and handlers

| Type | Handler produces |
|------|-----------------|
| `recipe` | Normalized ingredients + steps + Notes section. Cookbook JSON bridge output. |
| `business_idea` | Structured one-pager: problem, solution, why-now, risks, next steps. |
| `thought` | Distilled, theme-tagged, wikilinked reflection. `library/themes.md` updated. |
| `schedule` | Parsed events, split past vs. upcoming, fed to `/notes-digest`. |
| `shopping` | Consolidated deduplicated master list at `04_archive/shopping/current.md`. |
| `work` | Cleaned and tagged notes at `04_archive/work/`. |
| `reference` | Kept verbatim, instantly searchable at `04_archive/reference/`. |
| `personal` | Cleaned and tagged at `04_archive/personal/`. |
| `misc` | Low-confidence review bucket: clean and park for manual triage. |

---

## Sample data

This public mirror ships with eleven fictional sample notes in `00_inbox/seed/`
across seven types (recipe, business_idea, thought, schedule, shopping, work,
reference). A pre-seeded `00_inbox/queue.txt` points to all eleven.

To see classification output immediately:

```bash
python3 01_classify/classify.py
# -> 01_classify/output/classified.jsonl   (all results)
# -> 01_classify/output/review.md          (ambiguous tail)
```

Expected result: ten notes resolve cleanly at high or medium confidence. One
reference-style note (`sample-home-network.md`) scores as a recipe on its
digit-heavy body while its folder weak-label says reference. That disagreement
sends it to `review.md`, demonstrating the low-confidence path that triggers
the LLM tie-break during a full pipeline run.

All real personal notes were excluded from this public mirror. Only the
fictional seed notes are included.

---

## Quick start

**Requirements:** Python 3.10+ (stdlib only for classify and route). The
AppleScript exporter requires macOS.

```bash
git clone https://github.com/jamjamma/notes-brain-public.git
cd notes-brain-public

# Classify the sample notes (no API key needed)
python3 01_classify/classify.py

# Inspect results
cat 01_classify/output/classified.jsonl
cat 01_classify/output/review.md
```

To run the full pipeline on your own notes in Claude Code:

```bash
# 1. Export from Apple Notes (macOS only, scrubs secrets automatically)
python3 _config/exporter/export_notes.py

# 2. Run the full pipeline via the /process-notes command in Claude Code
# (classify -> route -> handle -> archive -> index)
```

The `/process-notes`, `/ask-notes`, and `/notes-digest` commands are defined in
`_config/commands/` and are run by the Claude Code agent, not directly from
the shell. See `CLAUDE.md` for the full command reference.

---

## Repo layout

```
notes-brain/
  CLAUDE.md                     # Project context and house rules for Claude Code
  CONTEXT.md                    # Task router: which stage owns which request
  JOURNAL.md                    # How this project evolved and lessons learned

  00_inbox/
    queue.txt                   # List of notes awaiting processing
    seed/                       # Eleven fictional sample notes (this public mirror)
    incoming/                   # Landing zone for live exports

  01_classify/
    classify.py                 # Heuristic scorer + confidence gating
    CONTEXT.md                  # Stage contract
    output/                     # classified.jsonl, review.md (generated)

  02_route/
    route.py                    # Dispatch: classified.jsonl -> per-handler queue.txt
    CONTEXT.md                  # Stage contract

  03_handlers/
    clean_handler.py            # Deterministic cleaner for schedule/shopping/work/
    flagship_processor.py       # LLM distillation for recipe/thought/business_idea
    recipe/                     # Recipe handler spec
    business_idea/              # Business idea handler spec
    thought/                    # Thought handler spec
    schedule/  shopping/  work/
    reference/  personal/  misc/

  04_archive/                   # Canonical deduped notes by type (generated)
  library/
    INDEX.md                    # Master retrieval index (generated)
    themes.md                   # Thought theme graph (generated)
    build_index.py              # Index builder

  _config/
    commands/                   # /process-notes, /ask-notes, /notes-digest specs
    exporter/                   # AppleScript Apple Notes exporter + secret scrubber
    templates/                  # Structured-output template per handler type
    lib/                        # html2md and secret-scrub helpers
```

---

## Design decisions

**Immutability.** Handlers write new files into `04_archive/`. They never
mutate the originals in `00_inbox/`. The inbox is append-only.

**Secret scrubbing.** The exporter rewrites `sk-ant-`, `sk-`, and
token-shaped strings to `[REDACTED-SECRET]` before any note is written to
disk. The archive therefore never contains live API keys.

**Bilingual preservation.** Notes mix English and Korean. Korean text is
preserved verbatim throughout the pipeline, including Korean culinary units in
recipes and Korean words in the classifier vocabulary.

**Reflection-marker preservation.** Lines beginning with `w:`, `s/w:`, or
`n/w:` (what / so-what / now-what) are kept verbatim by all handlers. They are
a first-class signal for the thought classifier as well as a content invariant.

**Deduplication.** Reprocessing a note replaces its archive entry. The
clean handler wipes a type's archive before rebuilding to prevent duplicate
slugs accumulating across runs.

**Cost-aware classification.** The heuristic pass is deterministic and has no
API cost. The LLM tie-break is scoped to the review queue only (7.8% on the
real corpus). Flagship LLM distillation for recipe, thought, and business_idea
notes is a separate manual step, model-routed (Haiku for recipe, Sonnet for
thought and business_idea).

---

## Using with Claude Code

This project includes a `CLAUDE.md` that gives Claude Code full context on the
pipeline, commands, and house rules.

```bash
claude    # Start Claude Code: reads CLAUDE.md automatically
```

From there, use `/process-notes` to drain the inbox, `/ask-notes` to query
the archive, and `/notes-digest` to resurface actionable items.

---

## License

MIT: see [LICENSE](LICENSE).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).
