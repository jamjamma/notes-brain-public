# 03_handlers — Stage Contract (shared)

Each subfolder is one note type's handler: the per-type high-quality logic.
A handler is a mini-distill stage with a structured-output template
(`_config/templates/<type>.md`) and a quality gate. Handlers are where the
system earns its keep, so this is where future depth gets added.

## Shared contract (every handler)

### Inputs
- Its own `queue.txt` (note paths routed to it by `02_route`).
- Its template at `_config/templates/<type>.md`.

### Process
1. Read each queued note fresh.
2. Clean: HTML artifacts already gone (exporter did html2md); normalize smart quotes, strip noise, fix the title. Preserve Korean and `s/w:`/`n/w:` markers verbatim.
3. Structure per the type template (see each handler's own CONTEXT.md for the type-specific shape).
4. Dedupe against existing archive entries of the same type (content-similar -> merge or link, not duplicate).
5. Write the structured note to `04_archive/<type>/` with frontmatter (type, tags, source_date, links).
6. Pass a one-line index entry to `library/INDEX.md`.

### Outputs
- Cleaned, structured note in `04_archive/<type>/`.
- Index entry in `library/INDEX.md` (and any per-type index, e.g. `library/themes.md`).

### Quality gate (every handler)
- Output conforms to the type template (all required sections present).
- No invented facts: structure only what the note says. Empty fields stay empty, not fabricated.
- Dedup ran. Title is human-meaningful (not `Business Idea-7`).

## Handler roadmap

- v1 flagship handlers with real logic: **recipe, business_idea, thought**.
- v1 stub handlers (clean + tag + archive): schedule, shopping, work, reference, personal, misc.
- Later: schedule -> Google Calendar, shopping consolidation, recipe -> Cookbook JSON bridge. See each handler's CONTEXT.md.
