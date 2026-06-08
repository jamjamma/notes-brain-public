# 02_route — Stage Contract

Pure dispatch. Reads each classification record and sends the note to its
handler. No content logic lives here: routing is a lookup, not a decision.

## Inputs

- `01_classify/output/classified.jsonl` (type per note).

## Process

1. For each record, map `type` -> `03_handlers/<type>/`.
2. Append the note path to that handler's worklist (`03_handlers/<type>/queue.txt`).
3. `misc` and any `confidence < threshold` notes go to `03_handlers/misc/` regardless of nominal type, so nothing low-confidence is acted on aggressively.

## Outputs

- Per-handler `queue.txt` files, each listing the notes that handler must process.

## Invariants

- Routing is total: every classified note lands in exactly one handler queue.
- Routing never edits note content. It only decides *where* a note goes.
