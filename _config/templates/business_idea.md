# Business idea handler template

The archived form of a business-idea note. The handler polishes a raw,
half-formed idea into a structured one-pager you can actually evaluate and
plan against later. Structure only what the note says or clearly implies;
mark anything absent as `(not captured)` rather than inventing it.

## Output file: `04_archive/business_idea/<slug>.md`

```markdown
---
title: "<idea name, a real noun phrase, not 'Business Idea-7'>"
type: business_idea
tags: [<sector, model, 3-6 lowercase-hyphenated>]
source_date: <YYYY-MM-DD>
source: apple-notes
stage: seed            # seed | exploring | parked
score: <1-5 conviction, your honest read of how promising as written>
links: []
---

# <idea name>

**One-liner.** <one sentence: what it is, for whom.>

## Problem
<the pain it addresses. (not captured) if the note never says.>

## Who it is for
<target user / customer.>

## Solution
<what gets built or offered.>

## Why now
<timing, enabling shift. Often the AI-tooling angle in these notes.>

## Monetization
<how it makes money, if stated.>

## Risks / open questions
<the note's own doubts ("competition?"), plus the obvious gaps.>

## Next 3 steps
1. <smallest concrete validation step>
2. ...
3. ...
```

## Rules

- The `## Next 3 steps` section is the handler's value-add: even a one-line
  idea should get three concrete, cheap validation steps so it is plannable.
  Keep them realistic for a solo founder with free-tier tools.
- `score` is your honest 1-5 read of the idea as written, not a sales pitch.
- Preserve the original phrasing of the core insight; polish around it.
- Dedupe against existing ideas; link variations with `[[wikilinks]]`.
```
