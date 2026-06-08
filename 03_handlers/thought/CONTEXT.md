# thought handler

Distills reflective / philosophical notes and connects them into a growing
web of themes. The second-brain move, applied to personal thinking. Flagship
handler. Inherits the shared contract in `../CONTEXT.md`; template at
`_config/templates/thought.md`.

## Process (per note in `queue.txt`)

1. Read the note. Clean lightly: fix obvious typos, break run-ons into
   readable lines. DO NOT change meaning, add arguments, or "improve" the
   idea. Keep the user's voice and all Korean verbatim.
2. Preserve `s/w:` / `n/w:` / `w:` markers EXACTLY (what / so-what / now-what).
   Never paraphrase or drop them.
3. Assign 2-5 theme tags. Reuse existing tags from `library/themes.md` before
   coining new ones, so thoughts on the same theme link up.
4. Find related archived thoughts (same themes) and link them in `## Threads`
   with `[[wikilinks]]`. One thought stays one note; relate, do not merge.
5. Write to `04_archive/thought/<slug>.md`; emit the index line; update
   `library/themes.md` with any new theme and this note under it.

## library/themes.md

The thematic index: each theme heading lists the thoughts under it as
wikilinks. This is how `/ask-notes "what do I think about X"` answers, and
how the thought web becomes more than a pile.

## Quality gate

- Reflection markers preserved verbatim (diff the original to confirm).
- Voice and meaning unchanged; no fabricated reasoning.
- At least one theme tag; threads linked when a matching theme exists.
