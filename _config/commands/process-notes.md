# /process-notes

Drains the inbox and runs each new note through the full pipeline:
classify -> route -> handle -> archive -> index. The orchestrator. Modeled on
second-brain's /process-inbox.

## Steps

1. **Refresh classification + routing (deterministic, cheap).**
   ```bash
   python3 01_classify/classify.py
   python3 02_route/route.py
   ```
   This rebuilds `01_classify/output/{classified.jsonl,review.md}` and the
   per-handler `03_handlers/<type>/queue.txt` worklists.

2. **Resolve the tie-break queue first.** Read `01_classify/output/review.md`
   (the genuine conflicts, ~8% of notes). For each, read the note and decide
   its type from content. This is the LLM tie-break the heuristic deferred.
   Move each resolved note's path into the right handler queue; record the
   decision so the classifier can learn from it later (instinct log).

3. **Run each handler over its queue.** For each non-empty
   `03_handlers/<type>/queue.txt`, follow that handler's `CONTEXT.md` and its
   `_config/templates/<type>.md` to produce a structured note in
   `04_archive/<type>/`. Flagship handlers (recipe, business_idea, thought)
   do full distillation; stub handlers clean + tag + archive.

4. **Update the library.** Append each new note's index line to
   `library/INDEX.md`; for thoughts, update `library/themes.md`.

5. **Mark processed.** Append handled note paths to `00_inbox/processed.txt`
   and clear them from `00_inbox/queue.txt`.

6. **Commit.** One commit summarizing counts per type.

## Notes

- Idempotent: a note already in `processed.txt` is skipped.
- Handlers may reroute a misclassified note (recipe handler bouncing a fridge
  inventory to personal); honor the reroute and log it.
- Secrets are already scrubbed at export, so nothing here can leak a key.
- Scope control: process in batches (e.g. one handler type at a time) to keep
  each run within a healthy context window.
