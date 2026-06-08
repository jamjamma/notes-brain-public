# /ask-notes <question>

Answers a question across the archived notes. The recall layer. Modeled on
second-brain's /ask-library.

## Steps

1. **Locate candidates.** Search `04_archive/` and the indexes:
   - `library/INDEX.md` for any-type lookups ("find my pasta recipe").
   - `library/themes.md` for thought questions ("what do I think about X").
   - Fall back to `grep -ri` over `04_archive/` for content the indexes miss.
2. **Read the matching notes** (not the whole archive: just the candidates).
3. **Answer from the notes, with citations.** Quote or link the specific
   archived notes (`[[slug]]`) the answer rests on. If the archive does not
   contain it, say so plainly. Never fabricate a note or a remembered fact.

## Examples

- "find my tomato pasta recipe" -> returns
  `04_archive/recipe/tomato-pasta.md`.
- "what business ideas did I have about no-code tools" -> searches
  business_idea archive + tags, returns matches with their scores.
- "what do I think about consciousness" -> reads `library/themes.md` under
  `## consciousness`, returns the linked thoughts.

## Rules

- Grounded only in `04_archive/`. The answer cites real archived notes.
- Korean queries and content are handled in Korean; do not translate unless asked.
