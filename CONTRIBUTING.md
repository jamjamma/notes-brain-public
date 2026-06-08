# Contributing to notes-brain

## Development setup

```bash
git clone https://github.com/jamjamma/notes-brain-public.git
cd notes-brain-public

# No install step: classify.py and route.py use stdlib only.
# Python 3.10+ required.

# Verify the classifier runs on the sample notes:
python3 01_classify/classify.py
```

Expected output: ten notes classified, results in
`01_classify/output/classified.jsonl` and `01_classify/output/review.md`.

## Running the classifier on the samples

```bash
# Classify all notes in queue.txt
python3 01_classify/classify.py

# Classify a random subset (useful for quick iteration)
python3 01_classify/classify.py --sample 5

# Inspect what went to the review queue
cat 01_classify/output/review.md
```

The sample set is small enough that you can read every result by hand and
compare it to the note content. That is the fastest way to calibrate a new
scorer.

## Adding a new note type

Adding a type requires four coordinated changes.

### 1. Add the type to the vocabulary

In `01_classify/classify.py`, add the new type name to the `TYPES` list near
the top. Keep it lowercase, underscored (`my_type`).

### 2. Write a content scorer

Add a `score_<type>` function alongside the existing scorers. The function
receives `(title: str, body: str, low: str)` where `low` is `body.lower()`,
and returns a non-negative float representing signal strength.

```python
def score_my_type(title: str, body: str, low: str) -> float:
    s = 0.0
    # Add keyword counts, regex matches, shape checks.
    # Return a higher number when the content strongly resembles this type.
    return s
```

Then register it in the `SCORERS` dict:

```python
SCORERS: dict[str, Callable[[str, str, str], float]] = {
    ...
    "my_type": score_my_type,
}
```

Calibration advice: run the classifier on the samples, read any misfires, and
adjust thresholds. A scorer that fires broadly is worse than one that fires
narrowly but precisely: the LLM tie-break catches the ambiguous tail.

### 3. Write a handler template

Create `_config/templates/my_type.md`. Follow the pattern of an existing
template (e.g., `recipe.md`). Include:

- The output path (`04_archive/my_type/<slug>.md`).
- The frontmatter contract (title, type, tags, source_date, source, links).
- The body structure the handler should produce.
- Any invariants (what to never invent, how to handle edge cases, dedup
  behavior).

### 4. Create the handler directory

Create `03_handlers/my_type/` with a `CONTEXT.md` that describes what the
handler does with a note of this type, what quality means for this type, and
what the handler's output contract is.

If the handler requires LLM distillation, add the handler spec to the
`flagship_processor.py` routing table. If it is a deterministic cleaner, add
it to `clean_handler.py`.

## Branch and pull request workflow

1. Fork the repo and create a feature branch: `git checkout -b add-my-type`.
2. Make your changes. Keep commits focused: one commit per logical change.
3. Run `python3 01_classify/classify.py` and confirm no regressions on the
   sample notes.
4. Open a pull request with a description that includes:
   - What type you are adding and why.
   - Sample classification output showing the new scorer firing correctly.
   - Any edge cases you considered or deferred.

Commit message format: `type: description` where type is one of `feat`, `fix`,
`refactor`, `docs`, `test`, `chore`.

## House rules (apply to all contributions)

- No em-dashes or en-dashes in any generated or authored text. Use periods,
  commas, colons, or regular hyphens.
- Korean text is preserved verbatim. Do not translate or normalize it.
- Lines beginning with `w:`, `s/w:`, or `n/w:` are kept verbatim in all
  handler output. Do not rewrite or drop them.
- Handlers write to `04_archive/`. They do not mutate `00_inbox/` originals.
- No secrets in source or in test fixtures. If a sample note needs a
  credential-shaped value, use an obviously fictional placeholder.

## Reporting issues

Open a GitHub issue with:

- What you expected to happen.
- What actually happened (paste the relevant lines from `classified.jsonl` or
  `review.md`).
- The note content or a minimal reproduction (remove any personal data).
- Your Python version and OS.

## Using Claude Code for development

This project includes a `CLAUDE.md` that gives Claude Code full pipeline
context. Running `claude` in the project root will load it automatically,
letting you ask questions like "why did this note classify as misc?" or
"add a scorer for type X" and get grounded, accurate answers.
