# recipe handler

Normalizes recipe notes into a clean, structured, deduped form. Flagship
handler (real logic, not a stub). Inherits the shared contract in
`../CONTEXT.md`; template at `_config/templates/recipe.md`.

## Process (per note in `queue.txt`)

1. Read the note. Confirm it really is a recipe: ingredients and/or cooking
   steps. If it is a fridge inventory, restaurant wish-list, or shopping list
   that slipped through, REROUTE it (append its path to the correct handler's
   queue, drop from here) and log the reroute. This is the second line of
   defense for classifier edge cases.
2. Extract the dish name (clean title), ingredients (quantity first when the
   note gives one), and steps. Keep the note's own units and any Korean
   ingredient names verbatim.
3. Dedupe: if `04_archive/recipe/<slug>.md` already exists for the same dish,
   merge new detail instead of creating a duplicate.
4. Write the structured note per the template to `04_archive/recipe/<slug>.md`.
5. Emit the index line for `library/INDEX.md`.

## Cookbook bridge (v2, opt-in)

After archiving, a recipe is eligible to sync to the Cookbook app, which
stores recipes in localStorage via its `Recipe[]` shape
(`Projects/cookbook/src/lib/types.ts`). The bridge emits a JSON array in that
shape to `04_archive/recipe/_cookbook_export.json` for Cookbook's import page
to ingest. Confirm with the user before the first export (cross-project write).

## Quality gate

- Output matches the template (Ingredients + Steps present).
- No invented ingredients, amounts, or steps. Empty Notes section if the note
  had no remarks.
- Title is the dish, not a generic stub.
