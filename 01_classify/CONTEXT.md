# 01_classify — Stage Contract

Decides what type each inbox note is, with a confidence score. Replaces the
brittle hardcoded `categorize_notes.py`. Cost-aware: cheap heuristics first,
LLM only for the ambiguous tail (per the regex-vs-llm doctrine).

## Inputs

- One inbox note (`00_inbox/.../note.md`) with optional `weak_label` frontmatter.
- The type vocabulary: recipe, business_idea, thought, schedule, shopping, work, reference, personal, misc.

## Process

1. **Heuristic pass** (`classify.py`): score the note against per-type signals:
   - `weak_label` (folder of origin) as a strong prior when present.
   - Title and body keyword/shape rules (e.g. ingredient lines + quantities -> recipe; dated day lines -> schedule; "to buy" + item list -> shopping; `s/w:`/reflective prose -> thought).
2. **Decide**:
   - If top signal is clear and margin over runner-up is wide -> assign type with high confidence.
   - If ambiguous (low margin, or weak_label disagrees with content) -> **LLM tie-break** on that note only.
   - If still unclear -> `misc` with low confidence (review bucket, not a guess).
3. Emit one record per note.

## Outputs

- `output/classified.jsonl` one record per note:
  `{path, type, confidence, reason, weak_label, method: "heuristic"|"llm"}`.
- Low-confidence records also listed in `output/review.md` for human spot-check.

## Invariants

- Never silently overrule a confident content signal with the weak label, or vice versa: disagreement triggers the LLM tie-break, which is logged in `reason`.
- Deterministic for the heuristic path: same note in, same record out.
