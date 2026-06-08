"""Cookbook bridge: convert archived recipe notes into the exact Recipe[] JSON
shape the Cookbook app stores in localStorage, so structured recipes can be
loaded without re-extracting them through Cookbook's Claude /api/extract.

Reads 04_archive/recipe/*.md, writes 04_archive/recipe/_cookbook_export.json.
This is a notes-brain-side artifact only: it does NOT write into the Cookbook
project. Loading it into Cookbook's localStorage is a separate, user-confirmed
step (a browser-console snippet is printed at the end).

Recipe shape (from cookbook/src/lib/types.ts):
  { id, title, description?, servings?, ingredients: {amount,unit,item}[],
    steps: string[], tags?, source?, createdAt }

Usage:
    python3 03_handlers/recipe/cookbook_bridge.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "_config" / "lib"))
import notes_lib as nl  # noqa: E402

RECIPE_DIR = PROJECT / "04_archive" / "recipe"
OUT = RECIPE_DIR / "_cookbook_export.json"
STORAGE_KEY = "notes_brain_recipes"

UNITS = {"tbsp", "tbs", "tb", "tsp", "g", "kg", "ml", "l", "cup", "cups",
         "oz", "lb", "clove", "cloves", "컵", "큰술", "작은술"}


def parse_ingredient(line: str) -> dict[str, str]:
    """Split 'X unit item' into {amount, unit, item}. Best-effort: if there is
    no leading quantity, the whole line is the item."""
    toks = line.split()
    amount, unit, rest = "", "", toks
    if toks and re.match(r"^\d+([./]\d+)?$", toks[0]):
        amount, rest = toks[0], toks[1:]
        if rest and rest[0].lower().strip(".") in UNITS:
            unit, rest = rest[0], rest[1:]
    elif toks:
        # handle joined forms like "4tb" or "3tsp"
        m = re.match(r"^(\d+(?:[./]\d+)?)([a-z]+)$", toks[0], re.IGNORECASE)
        if m and m.group(2).lower() in UNITS:
            amount, unit, rest = m.group(1), m.group(2), toks[1:]
    return {"amount": amount, "unit": unit, "item": " ".join(rest).strip()}


def section(body: str, name: str) -> list[str]:
    """Return the bullet/numbered lines under a '## name' heading."""
    lines = body.splitlines()
    out, grab = [], False
    for ln in lines:
        if re.match(rf"^##\s+{re.escape(name)}\b", ln, re.IGNORECASE):
            grab = True
            continue
        if grab and ln.startswith("## "):
            break
        if grab:
            item = re.sub(r"^\s*(\d+[.)]|[-*])\s*", "", ln).strip()
            if item:
                out.append(item)
    return out


def convert_one(path: Path, idx: int) -> dict | None:
    fm, body = nl.split_frontmatter(path.read_text(encoding="utf-8", errors="replace"))
    if fm.get("type") != "recipe":
        return None
    ingredients = [parse_ingredient(x) for x in section(body, "Ingredients")]
    steps = section(body, "Steps")
    notes = section(body, "Notes")
    tags = []
    if fm.get("tags"):
        tags = [t.strip() for t in fm["tags"].strip("[]").split(",") if t.strip()]
    date = fm.get("source_date", "2026-01-01")
    recipe = {
        "id": f"nb-{path.stem}",
        "title": fm.get("title", path.stem),
        "ingredients": ingredients,
        "steps": steps,
        "tags": tags,
        "source": "apple-notes (notes-brain)",
        "createdAt": f"{date}T00:00:00.000Z",
    }
    if fm.get("servings"):
        recipe["servings"] = fm["servings"]
    if notes:
        recipe["description"] = " ".join(notes)
    return recipe


def main() -> None:
    files = sorted(p for p in RECIPE_DIR.glob("*.md") if not p.name.startswith("_"))
    recipes = [r for i, p in enumerate(files) if (r := convert_one(p, i))]
    OUT.write_text(json.dumps(recipes, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(recipes)} recipes to {OUT.relative_to(PROJECT)}")
    print("\nTo load into Cookbook (run in the Cookbook tab's browser console,")
    print("after confirming you want to merge these in):\n")
    print(f"  const incoming = /* paste {OUT.name} contents */;")
    print(f'  const key = "{STORAGE_KEY}";')
    print("  const cur = JSON.parse(localStorage.getItem(key) || '[]');")
    print("  const seen = new Set(cur.map(r => r.title.toLowerCase()));")
    print("  const merged = [...cur, ...incoming.filter(r => !seen.has(r.title.toLowerCase()))];")
    print("  localStorage.setItem(key, JSON.stringify(merged));")
    print("  location.reload();")


if __name__ == "__main__":
    main()
