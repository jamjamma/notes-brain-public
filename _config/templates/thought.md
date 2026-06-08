# Thought handler template

The archived form of a reflective / philosophical note. The handler does the
second-brain move: clean the prose lightly, name the themes, and link the
thought to related ones so a web of thinking accretes over time. This is
distillation, not rewriting: keep the user's voice and ideas intact.

## Output file: `04_archive/thought/<slug>.md`

```markdown
---
title: "<a short faithful title, often the core claim>"
type: thought
tags: [<2-5 theme tags, lowercase-hyphenated, drawn from library/themes.md>]
source_date: <YYYY-MM-DD>
source: apple-notes
links: [<wikilinks to thematically related thoughts>]
---

# <title>

<the thought, lightly cleaned: fix obvious typos, straighten run-ons into
readable lines, but DO NOT change the meaning, add arguments, or "improve"
the idea. Keep Korean verbatim.>

## Reflection
<Preserve any s/w: / n/w: / w: markers from the original EXACTLY as written.
If the note had none, omit this section. Never invent reflection lines.>

## Threads
<1-3 bullets connecting this to other archived thoughts by theme, each a
[[wikilink]]. Empty on the first note of a new theme.>
```

## Rules

- Reflection markers (`s/w:`, `n/w:`, `w:`) are sacred: copy them verbatim,
  never paraphrase, never drop. They are the user's what / so-what / now-what
  framework.
- Theme tags are the connective tissue. Reuse existing tags from
  `library/themes.md` before coining a new one, so threads actually link up.
- Do not merge distinct thoughts into one note even if related; link them via
  `## Threads` instead. One thought, one note.
- Keep the user's voice. A thought is not a business idea: no "next steps",
  no scoring, no actionability pressure.
```
