# business_idea handler

Polishes raw, half-formed business-idea notes into structured one-pagers you
can evaluate and plan against. Flagship handler. Inherits the shared contract
in `../CONTEXT.md`; template at `_config/templates/business_idea.md`.

## Process (per note in `queue.txt`)

1. Read the note. Find the core insight (often one or two sentences buried in
   stream-of-consciousness). Preserve its original phrasing; polish around it.
2. Fill the template sections from what the note says or clearly implies. Mark
   genuinely absent sections `(not captured)` rather than inventing content.
3. Write the `## Next 3 steps`: this is the handler's value-add. Even a
   one-line idea gets three concrete, cheap validation steps realistic for a
   solo founder (bias toward free-tier tools and open-source options).
4. Give an honest `score` (1-5 conviction as written) and a real `title`
   (a noun phrase, never `Business Idea-7`).
5. Dedupe / link variations of the same idea with `[[wikilinks]]`.
6. Write to `04_archive/business_idea/<slug>.md`; emit the index line.

## Ideas review queue

Append a one-line entry per idea to `04_archive/business_idea/_review_queue.md`
(title, score, one-liner, source_date), sorted by score. This is what
`/notes-digest` surfaces as "an idea to revisit".

## Quality gate

- All template sections present; absent ones marked `(not captured)`, not faked.
- Exactly three concrete next steps.
- Score is honest, not promotional.
