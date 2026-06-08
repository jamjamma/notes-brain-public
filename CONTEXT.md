# Task Router

Maps an incoming task to the stage or command that owns it. A pointer,
not a contract. Stage contracts live in each stage's `CONTEXT.md`.

## When the request is...

- "process my notes" / "run the pipeline" -> `/process-notes`
  (drains `00_inbox/queue.txt`, chains classify -> route -> handler -> archive)
- "pull new notes from Apple Notes" / "export" -> `_config/exporter/`
- "classify this note" / "what type is this" -> `01_classify/`
- "route this classified note" -> `02_route/`
- "clean / structure this <type> note" -> `03_handlers/<type>/`
- "file this into the archive" / "update the index" -> `04_archive/` + `library/`
- "what did I note about X" / "find my recipe for Y" -> `/ask-notes`
- "what should I act on" / "resurface" -> `/notes-digest`

## Stage chain

`/process-notes` reads the queue and runs each note through
01 -> 02 -> 03 -> 04 as a chain. Each stage's `CONTEXT.md` defines its
own Inputs / Process / Outputs contract; this router does not duplicate them.

## Note types and their handlers

| Type | Handler | What it produces |
|------|---------|------------------|
| recipe | `03_handlers/recipe/` | normalized recipe -> `04_archive/recipe/` + Cookbook JSON bridge |
| business_idea | `03_handlers/business_idea/` | structured one-pager -> `04_archive/business_idea/` + ideas review queue |
| thought | `03_handlers/thought/` | distilled + theme-tagged + linked -> `04_archive/thought/` + `library/themes.md` |
| schedule | `03_handlers/schedule/` | parsed events, past vs upcoming -> digest (+ Calendar later) |
| shopping | `03_handlers/shopping/` | consolidated master list -> `04_archive/shopping/current.md` |
| work | `03_handlers/work/` | cleaned + tagged -> `04_archive/work/` |
| reference | `03_handlers/reference/` | cleaned, instantly searchable -> `04_archive/reference/` |
| personal | `03_handlers/personal/` | cleaned + tagged -> `04_archive/personal/` |
| misc | `03_handlers/misc/` | low-confidence review bucket; clean + park |

## What this file is NOT

A contract. Stage contracts live in each stage's `CONTEXT.md`. Reference
material (templates, exporter, lib) lives under `_config/`. This file
stays short by design.
