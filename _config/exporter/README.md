# Exporter + automation

How new notes get out of Apple Notes and into notes-brain, and how to run the
whole thing on a schedule.

## The exporter (two-pass, incremental)

Apple Notes has no clean markdown export, and bulk-fetching every note body in
one Apple Event errors on large libraries (-1741). So the exporter is two-pass:

1. `dump_meta.applescript` bulk-fetches `id + ISO mod-date + name` for every
   note in one Apple Event (instant, even for 1200+ notes).
2. `export_notes.py` diffs that against `state.json` and, for each new or
   changed note, calls `dump_body.applescript` to fetch just that one body,
   converts HTML to markdown (`notes_lib`), scrubs secrets, and writes it to
   `00_inbox/incoming/`.

```bash
python3 _config/exporter/export_notes.py            # export new/changed notes
python3 _config/exporter/export_notes.py --dry-run  # report only, write nothing
python3 _config/exporter/export_notes.py --init     # baseline: mark all current
                                                    # notes known, fetch no bodies
python3 _config/exporter/export_notes.py --limit 5  # cap bodies fetched (testing)
```

`state.json` (git-ignored, machine-local) holds `note-id -> mod-date`, so runs
are incremental. Secrets (`sk-ant-`, `sk-`, tokens) are redacted before any
write, so the inbox and git never hold a live credential. This is verified: a
note that contained an API key exports as `[REDACTED-SECRET]`.

### One caveat: the since-seed baseline

The initial seed is a one-time import of the iCloud `Notes Organized`
folder. The exporter has been `--init`-ed, so it is caught up: it treats every
note currently in Apple Notes as known and exports only notes changed from now
on. A handful of notes that differ between the current Notes app and the seed
(mostly recent or transient: api-key notes, deploy pings, duplicate
"thoughts") are therefore treated as already-covered. If you want a full
re-import instead, delete `state.json` and run `export_notes.py` (it will fetch
all note bodies, a couple of minutes), then dedupe against the seed.

## The pipeline (deterministic, safe to schedule)

`run_pipeline.sh` runs the no-judgement, no-API part end to end:

```
export new/changed  ->  classify  ->  route  ->  clean handlers  ->  commit
```

It deliberately does NOT run flagship distillation (recipe / business_idea /
thought), which needs an API key and benefits from agent judgement. The clean
handlers are idempotent, so re-running is safe.

## Schedule it (launchd)

```bash
# edit the two absolute paths in the plist to match your machine first
cp _config/exporter/com.notesbrain.export.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.notesbrain.export.plist
launchctl start com.notesbrain.export       # run once now
```

First run prompts for Automation permission to control Notes (System Settings >
Privacy & Security > Automation). Grant it once. Logs go to `pipeline.log` /
`pipeline.err.log` (git-ignored).

## The two manual steps (by design)

- **Flagship distillation** turns recipe / business_idea / thought notes into
  structured archive notes via the Anthropic API:
  ```bash
  export ANTHROPIC_API_KEY=sk-ant-...        # your fresh key
  python3 03_handlers/flagship_processor.py thought
  python3 03_handlers/flagship_processor.py recipe
  python3 03_handlers/flagship_processor.py business_idea
  ```
- **Cookbook sync** loads archived recipes into the Cookbook app's localStorage
  (run `cookbook_bridge.py`, then paste the printed snippet into Cookbook's
  browser console). Cross-app, so you trigger it.
