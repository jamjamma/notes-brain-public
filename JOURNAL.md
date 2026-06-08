# notes-brain JOURNAL

How this project's structure and quality evolved, and the lessons worth
keeping. Not a data log. Newest entries at the bottom.

---

## 2026-06-07 — Phase 0 + Phase 1: exporter validated, project scaffolded

**What.** Decided how to get notes out of Apple Notes (Phase 0) and stood
up the project skeleton plus the seed corpus (Phase 1).

**Phase 0 — exporter spike.** Compared three ways to get Apple Notes into
markdown: AppleScript via `osascript`, `apple-notes-to-sqlite`, and the
existing static iCloud export. AppleScript won decisively: zero install,
clean HTML bodies (`<div>`, `<h1>`, `<ul class="checklist">`), and it is
the only live option that preserves note **modification dates** (needed for
incremental export) and **folder structure**. The SQLite route was moot:
`NoteStore.sqlite` is SIP-protected and not findable on this machine.
Korean text survives intact (verified with a sample Korean word).

**Security finding.** While sampling live notes, found a live Anthropic API
key in plaintext in one of the notes. The old iCloud export is
clean (0 keys), but the key was written after that export, so any live
export would pull it in. Built secret-scrubbing into the exporter as a hard
requirement and recommended rotating the key.

**Phase 1 — scaffold + seed.** Created the ICM/second-brain-style stage
layout (`00_inbox` -> `01_classify` -> `02_route` -> `03_handlers/<type>`
-> `04_archive` + `library`), wrote L0 `CLAUDE.md` and L1 `CONTEXT.md`, and
seeded the 1,147 clean notes from the iCloud corpus into `00_inbox`,
carrying folder-of-origin as a weak classification label.

**Why.** Phase 0 first because ingestion was the riskiest assumption: if we
could not reliably and safely get notes out of Apple Notes, nothing else
mattered. Seeding from the clean iCloud copy (not live notes) kept the first
git history free of the leaked key.

**s/w.** The hardest part of a notes system is not organizing the notes you
have; it is the pipe that keeps new ones flowing in without manual effort or
leaking secrets. De-risk the pipe first.

**n/w.** Build the classifier (Phase 2) to replace the brittle
`categorize_notes.py`, using folder-of-origin as a weak prior plus content
heuristics, LLM only for the ambiguous tail.

---

## 2026-06-07 — Phase 2: confidence-scored classifier replaces categorize_notes.py

**What.** Built `01_classify/classify.py`: per-type content scorers
(quantity+unit regex for recipe, dated day-lines for schedule, grocery nouns
for shopping, reflection markers and philosophy words for thought, and so on)
combined with the folder-of-origin weak label. Emits `{type, confidence,
reason, needs_review}` to `classified.jsonl`, with genuine conflicts split
out to `review.md`. The old `categorize_notes.py` (a wall of hardcoded title
regexes) is superseded; left untouched in iCloud since it is the user's file.

**Calibration was empirical, not guessed.** First pass flagged 63% of notes
for review. Three fixes, each driven by reading the actual misfires:
1. Separated "low confidence" from "needs review". A terse address note has
   weak content signal but its folder label is the best evidence: that is a
   low-confidence accept, not a conflict. Only genuine content-vs-folder
   conflicts go to the tie-break queue.
2. Found the recipe scorer matching "30 L" inside a time-range note ("6:30~7:30 XYZ", the liter
   unit catching the capital L of an acronym after a time). Added a trailing
   word boundary to the measure regex. Recipe false positives dropped from 78
   to 44.
3. Gated the reference digit-ratio rule by length so short date-like notes
   (e.g. "2-9-21, 1230 reminder") stop masquerading as reference.

**Result.** Review queue under 8% of the corpus, all genuine ambiguities (mostly
consulting to-do lists that could be work or schedule). High-confidence
sample spot-check ~93% correct.

**s/w.** A classifier's review queue is only useful if it means "genuinely
ambiguous", not "short". Conflating low-confidence with needs-review buries
the real ambiguities under hundreds of fine terse notes. Separate the two.

**n/w.** Build the router (02) and the three flagship handlers (recipe,
business_idea, thought). Handlers are the second line of defense that catches
classifier edge cases (the recipe-with-no-quantities that slipped to
shopping) by re-reading content.

---

## 2026-06-07 — Phase 3 + 4: router, flagship handlers, operable commands

**What.** Built the dispatch and the per-type value, then the command surface
that ties it together.

**Phase 3 — router + flagship handlers.** `02_route/route.py` reads the
classifier output and builds one worklist per handler, sending only genuine
conflicts to the misc tie-break queue (an early bug routed all 490
low-confidence notes to misc; fixed to route by needs_review alone, misc back
to 100). Wrote three structured-output templates and three handler specs
(recipe, business_idea, thought). Then proved the whole chain on real notes:
- A messy recipe note with vague, hand-entered amounts became a clean
  ingredients+steps recipe, the loose remarks preserved in Notes.
- A stream-of-consciousness `business idea` note became a structured one-pager
  with problem/solution/why-now/risks and three concrete next steps, honestly
  scored 2/5 for a crowded space.
- A bilingual `thought` note was lightly cleaned with its Korean preserved
  verbatim, the s/w: and n/w: markers kept verbatim, theme-tagged, and threaded
  to a related note.
Seeded `library/INDEX.md` and `library/themes.md` from these.

**Phase 4 — commands.** Wrote `/process-notes` (orchestrator: classify ->
route -> tie-break -> handle -> archive -> index -> commit), `/ask-notes`
(grounded recall over the archive + indexes, with citations), and
`/notes-digest` (resurface upcoming schedule, an idea to revisit, stale lists).
Verified retrieval: a keyword grep finds the right recipe, and themes.md
answers a thematic query over the thought notes.

**Why.** The handlers are where a notes system stops being a tidy pile and
starts being useful. Demonstrating real output on real notes (not just specs)
is the proof that the router-then-specialized-handler design delivers.

**s/w.** The classifier should be conservative and the handler content-aware:
two cheap checks beat one expensive perfect one. The recipe-without-quantities
that slipped to shopping is caught by the recipe/shopping handler re-reading,
not by over-tuning the classifier.

**n/w.** Phase 5: flesh out the stub handlers (schedule -> Calendar, shopping
consolidation, work/reference/personal cleaners) and the Cookbook JSON bridge.
Phase 6: automate export + /process-notes on a schedule so new notes flow in
hands-free.

---

## 2026-06-07 — Phases 5 + 6: full corpus processed, exporter live, automated

**What.** Took the system from "3 demo notes" to a populated, self-refreshing
second brain.

- **Deterministic clean handler** archived hundreds of non-flagship notes
  across schedule, shopping, work, reference, and personal types with no API
  cost, plus a deduped shopping master. Found and fixed a non-idempotency
  bug: re-runs were piling up duplicate slugs; the handler now wipes a type's
  archive before rebuilding.
- **Hand-distilled a flagship golden sample**: a handful of interlinked
  thoughts across two theme clusters, plus a few recipes and an idea. All
  wikilinks resolve; themes.md renders as a real graph in Obsidian.
- **Flagship batch processor** (`flagship_processor.py`): dependency-free
  stdlib urllib to the Anthropic Messages API, model-routed (recipe -> Haiku,
  business_idea + thought -> Sonnet), idempotent via per-handler processed.txt
  seeded with the golden samples. Verified prompt assembly + skip logic via
  --dry-run; live API round-trip left for the user's fresh key.
- **Cookbook bridge**: emits the exact `Recipe[]` shape from
  cookbook/src/lib/types.ts; load into Cookbook localStorage is a
  user-confirmed console step (no cross-project write performed).
- **Two-pass exporter**: the single-pass "body of every note" bulk fetch
  errored on the full library, so pass 1 bulk-fetches id+mod+name (instant)
  and pass 2 fetches each changed body by id. Verified live: scanned the whole
  library instantly, and a note that happened to contain an API key exported as
  [REDACTED-SECRET] (live secret-scrub proven), leak check clean, --init
  baselined to caught-up.
- **Automation**: run_pipeline.sh (export -> classify -> route -> clean) +
  a launchd plist for a daily run. Flagship distillation and Cookbook sync stay
  manual by design (API key + judgement, cross-app write).

**Why.** "Do everything" meant making the archive real (797 notes now) and the
ingestion hands-free, while keeping the two cost/permission-sensitive steps
(LLM distillation, cross-app writes) explicitly opt-in.

**s/w.** Two bugs only surfaced by running on the real corpus at scale, not on
samples: handler non-idempotency (duplicate slugs) and the AppleScript bulk
body limit. Sample-sized tests would have hidden both. Run the real volume.

**n/w.** User runs flagship_processor with a fresh key to distill the remaining
~260 flagship notes, optionally loads recipes into Cookbook, and loads the
launchd job. From then on, new Apple Notes flow in and organize themselves.
