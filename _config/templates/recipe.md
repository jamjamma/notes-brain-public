# Recipe handler template

The archived form of a recipe note. The handler normalizes the messy
original into this shape. Quantities and steps come ONLY from the note;
never invent ingredients or amounts. Preserve Korean ingredient names.

## Output file: `04_archive/recipe/<slug>.md`

```markdown
---
title: "<dish name, cleaned>"
type: recipe
tags: [<cuisine, protein, method, 3-6 lowercase-hyphenated>]
source_date: <YYYY-MM-DD>
source: apple-notes
servings: <if stated, else omit>
links: [<wikilinks to related recipes, optional>]
---

# <dish name>

## Ingredients
- <quantity> <ingredient>      # one per line, quantity first when known
- ...

## Steps
1. <step>
2. ...

## Notes
<any free-text remarks from the original: substitutions, "I don't measure",
source URL, etc. Empty if none. Never fabricated.>
```

## Rules

- If the note has ingredient lines but no clear steps, write the steps section
  as a single line: `1. Combine and cook to taste.` only if the note implies
  it; otherwise leave Steps with the one line the note gives.
- If the note is NOT actually a recipe (a fridge inventory, a restaurant wish
  list, a shopping list that slipped through), do not force it into recipe
  shape. Set its `type:` to the best fit from the FIXED vocabulary only:
  reference, shopping, personal, work, schedule, or misc. Never invent a new
  type name (not "restaurant-wishlist", not "note"). A reconcile pass then
  files it into the right folder by that type.
- Quantities stay in the note's own units (tbs, tsp, g, 컵). Do not convert.
- Dedupe: if an archived recipe with the same dish already exists, merge new
  detail in rather than creating a duplicate.
```
