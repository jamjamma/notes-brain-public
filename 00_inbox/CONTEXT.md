# 00_inbox — Stage Contract

The landing zone for notes that have not been processed yet. Notes arrive
two ways: the seed import (one-time, from the iCloud corpus) and the
exporter (ongoing, from live Apple Notes).

## Inputs

- Exporter output: scrubbed markdown notes written by `_config/exporter/export_notes.py`.
- Seed import: the 1,147 existing iCloud notes, copied under `seed/<category>/`.

## Process

1. Each incoming note is a single `.md` file with frontmatter (title,
   source, modified date, and `weak_label` = folder of origin when known).
2. The note's relative path is appended to `queue.txt` (one per line).
3. Already-processed notes are recorded in `processed.txt` and skipped.

## Outputs

- `queue.txt` unprocessed note paths, drained by `/process-notes`.
- `processed.txt` notes already pushed through the pipeline.
- Note files themselves, never mutated after landing (handlers read, copy, and transform into `04_archive/`).

## Invariants

- Secrets are already scrubbed before a note lands here. The inbox never
  holds a live credential.
- A note's inbox file is immutable. Reprocessing reads it fresh; it is not edited in place.
