"""Heuristic, confidence-scored note classifier. Replaces the brittle
hardcoded categorize_notes.py.

Cheap and deterministic: scores each note against per-type content signals,
combines with the folder-of-origin weak label as a prior, and emits a type
plus a confidence. Low-confidence or weak-label-disagreement notes are
flagged for an LLM tie-break (done by the agent during /process-notes), not
guessed at here.

Usage:
    python3 01_classify/classify.py            # classify whole queue
    python3 01_classify/classify.py --sample 40  # classify a random-ish sample
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Callable

PROJECT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT / "01_classify" / "output"

TYPES = [
    "recipe", "business_idea", "thought", "schedule",
    "shopping", "work", "reference", "personal", "misc",
]

WEAK_LABEL_PRIOR = 1.2   # bonus added to the folder-of-origin type
HIGH = 0.8
MEDIUM = 0.55
LOW = 0.3

# ---------------------------------------------------------------------------
# Signal helpers
# ---------------------------------------------------------------------------

# A quantity + unit, where the unit ends at a word boundary. The trailing
# \b stops single-letter units (l, g) from matching the capital in an
# acronym after a time, e.g. "6:30~7:30 LEK" must not read as "30 L".
_MEASURE = re.compile(
    r"\b\d+\s*([./]\s*\d+)?\s*"
    r"(tbsp|tbs|tb|tsp|kg|ml|cups|cup|oz|lb|cloves|clove|g|l|"
    r"숟갈|큰술|작은술|컵)\b",
    re.IGNORECASE,
)
_DATE_DAY = re.compile(
    r"^\s*\d{1,2}\s*(mon|tue|wed|thu|fri|sat|sun)\b", re.IGNORECASE | re.MULTILINE
)
_ITINERARY = re.compile(r"^\s*[MAE]\s*[-:]", re.MULTILINE)
_TIME = re.compile(r"\b\d{1,2}(:\d{2})?\s*(am|pm)\b", re.IGNORECASE)
_CHECKBOX = re.compile(r"^\s*-\s*\[\s*\]", re.MULTILINE)
_UK_POSTCODE = re.compile(r"\b[A-Z]{1,2}\d{1,2}[A-Z]?\s*\d[A-Z]{2}\b")

COOK_WORDS = ["cook", "bake", "fry", "boil", "roast", "simmer", "marinade",
              "marinate", "whisk", "preheat", "oven", "saute", "sauce",
              "볶", "끓", "굽", "삶", "재료", "레시피"]
BIZ_MARKERS = ["problem -", "solution -", "market size", "monetize",
               "monetise", "revenue model", "go to market", "business plan",
               "competition?", "moat", "mvp", "pitch", "startup", "start up",
               "investment strategy", "business model"]
PHIL_WORDS = ["nietzsche", "stoic", "existential", "free will", "consciousness",
              "meaning of life", "nihilism", "hedonism", "determinism",
              "utilitarian", "epicurus", "socrates", "aristotle", "diogenes",
              "human nature", "morality", "the universe", "multiverse"]
REFLECT_START = ["what if", "i think", "i believe", "imagine if", "do we",
                 "why do people", "one day", "in retrospect", "what is the"]
WORK_WORDS = ["bain", "bcg", "mckinsey", "accenture", "deloitte", "kpmg",
              "pwc", "jpmorgan", "goldman", "consulting", "consultant",
              "interview", "case study", "cover letter", "resume", "cv ",
              "internship", "application", "recruiter", "networking",
              "salary", "the offer", "partner interview", "client"]
SHOP_TITLE = ["to buy", "shopping", "groceries", "grocery", "장보기",
              "사다", "생필품", "to-buy", "to get"]
GROCERY = ["eggs", "rice", "milk", "soy sauce", "garlic", "onion", "chicken",
           "fruit", "bread", "butter", "sugar", "flour", "칫솔", "샴푸",
           "치약", "면도기", "로션", "바디", "간장", "맛술"]
REF_WORDS = ["wifi", "password", "passcode", "pin ", "account number",
             "tracking", "flight", "booking", "postcode", "road", "street",
             "jalan", "avenue", "zip code", "serial"]


def _count(words: list[str], text: str) -> int:
    return sum(1 for w in words if w in text)


# Each scorer returns a non-negative content score for its type.
def score_recipe(title: str, body: str, low: str) -> float:
    s = len(_MEASURE.findall(body)) * 1.6
    s += min(_count(COOK_WORDS, low), 4) * 0.6
    return s


def score_schedule(title: str, body: str, low: str) -> float:
    s = len(_DATE_DAY.findall(body)) * 2.0
    s += len(_ITINERARY.findall(body)) * 0.8
    s += len(_TIME.findall(body)) * 0.4
    if any(t in title for t in ["schedule", "itinerary", "to do", "todo",
                                "to-do", "plan", "agenda"]):
        s += 1.5
    # checkbox task-lists with imperative verbs lean schedule (vs shopping nouns)
    if _CHECKBOX.search(body) and _count(
        ["check", "message", "call", "send", "book", "finish", "email"], low
    ):
        s += 1.0
    return s


def score_shopping(title: str, body: str, low: str) -> float:
    s = 0.0
    if any(t in title for t in SHOP_TITLE):
        s += 2.5
    s += min(_count(GROCERY, low), 5) * 0.7
    # short list of bare nouns (few verbs) is shopping-shaped
    lines = [ln for ln in body.splitlines() if ln.strip()]
    if 2 <= len(lines) <= 25 and _CHECKBOX.search(body):
        s += 0.8
    return s


def score_business(title: str, body: str, low: str) -> float:
    s = 0.0
    if "business idea" in title or "business idea" in low:
        s += 2.5
    s += min(_count(BIZ_MARKERS, low), 4) * 1.0
    return s


def score_thought(title: str, body: str, low: str) -> float:
    s = 0.0
    if re.search(r"^\s*(s/w|n/w|w)\s*:", body, re.MULTILINE | re.IGNORECASE):
        s += 2.0
    if title.strip() in ("thoughts", "thought"):
        s += 1.5
    s += min(_count(PHIL_WORDS, low), 4) * 1.0
    s += min(_count(REFLECT_START, low), 3) * 0.7
    # long-ish first-person prose
    if len(body) > 240 and (" i " in low or low.startswith("i ")):
        s += 0.6
    return s


def score_work(title: str, body: str, low: str) -> float:
    s = min(_count(WORK_WORDS, low), 5) * 0.9
    if any(w in title for w in ["interview", "career", "job", "cv", "resume",
                                "cover letter", "prep"]):
        s += 1.5
    return s


def score_reference(title: str, body: str, low: str) -> float:
    s = min(_count(REF_WORDS, low), 4) * 0.8
    if _UK_POSTCODE.search(body):
        s += 1.5
    # A long, digit-heavy block with no prose is reference-shaped (account
    # numbers, codes). Gated by length so short date-like notes (2-9-21,
    # 1230 mum) do not masquerade as reference.
    digits = sum(c.isdigit() for c in body)
    if len(body) > 80 and digits / max(len(body), 1) > 0.2:
        s += 0.8
    return s


def score_personal(title: str, body: str, low: str) -> float:
    # weak catch-all: only a small base so it rarely beats a real signal
    return 0.3 if body.strip() else 0.0


SCORERS: dict[str, Callable[[str, str, str], float]] = {
    "recipe": score_recipe,
    "schedule": score_schedule,
    "shopping": score_shopping,
    "business_idea": score_business,
    "thought": score_thought,
    "work": score_work,
    "reference": score_reference,
    "personal": score_personal,
}


# ---------------------------------------------------------------------------
# Note parsing + classification
# ---------------------------------------------------------------------------

@dataclass
class Result:
    path: str
    type: str
    confidence: float
    method: str       # "heuristic" | "needs_llm"
    reason: str
    weak_label: str
    needs_review: bool


def parse_note(text: str) -> tuple[dict[str, str], str]:
    """Return (frontmatter dict, body)."""
    fm: dict[str, str] = {}
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            block = text[3:end]
            body = text[end + 4:].lstrip("\n")
            for line in block.splitlines():
                if ":" in line:
                    k, _, v = line.partition(":")
                    fm[k.strip()] = v.strip().strip('"')
    return fm, body


def classify(path: Path) -> Result:
    text = path.read_text(encoding="utf-8", errors="replace")
    fm, body = parse_note(text)
    weak = fm.get("weak_label", "")
    title = fm.get("title", "").lower()
    low = body.lower()
    rel = path.relative_to(PROJECT).as_posix()

    # empty / near-empty notes: nothing to go on, defer to weak label, review
    if len(body.strip()) < 12:
        return Result(rel, weak or "misc", LOW, "needs_llm",
                      "empty/near-empty note", weak, True)

    # pure content scores (no prior baked in), to read the content's own vote
    content = {t: SCORERS[t](title, body, low) for t in SCORERS}
    c_ranked = sorted(content.items(), key=lambda kv: kv[1], reverse=True)
    c_top_t, c_top_s = c_ranked[0]
    c_run_s = c_ranked[1][1]
    c_margin = c_top_s - c_run_s

    # Decision combines the content vote with the folder-of-origin weak label.
    # Agreement between the two independent signals is the strongest case;
    # conflict is what we route to the LLM tie-break.
    if not weak:
        # seed notes always carry a weak label; this path is for live notes
        if c_top_s >= 3 and c_margin >= 2:
            return Result(rel, c_top_t, HIGH, "heuristic",
                          f"content {c_top_t}({c_top_s:.1f}) clear", "", False)
        if c_top_s >= 1.5:
            return Result(rel, c_top_t, MEDIUM, "heuristic",
                          f"content {c_top_t}({c_top_s:.1f})", "", False)
        return Result(rel, c_top_t, LOW, "needs_llm",
                      f"weak content signal ({c_top_s:.1f})", "", True)

    agrees = (c_top_t == weak)
    base = f"content {c_top_t}({c_top_s:.1f}) vs weak={weak}"

    if agrees:
        # two signals corroborate. Confidence scales with content strength.
        conf = HIGH if c_top_s >= 2 else MEDIUM
        return Result(rel, weak, conf, "heuristic", f"{base}; agree", weak, False)

    if c_top_s < 1.2:
        # content has little to say, or only a lone weak keyword pointing
        # elsewhere (a single work term in a thought, etc). Not enough to
        # override the folder label, and not a real conflict. Accept the weak
        # label at low confidence; a content-aware handler can still reroute.
        return Result(rel, weak, LOW, "heuristic",
                      f"{base}; weak signal, trusting weak label", weak, False)

    if c_top_s >= 3 and c_margin >= 2:
        # content strongly disagrees and is internally decisive: reassign.
        return Result(rel, c_top_t, MEDIUM, "heuristic",
                      f"{base}; content overrides weak", weak, False)

    # genuine conflict: content leans one way, weak label another, neither sure
    return Result(rel, c_top_t, LOW, "needs_llm",
                  f"{base}; conflict, needs tie-break", weak, True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=0,
                    help="classify only every Nth note for a quick read")
    args = ap.parse_args()

    queue = (PROJECT / "00_inbox" / "queue.txt").read_text().splitlines()
    queue = [q for q in queue if q.strip()]
    if args.sample:
        step = max(1, len(queue) // args.sample)
        queue = queue[::step]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results: list[Result] = []
    for rel in queue:
        p = PROJECT / rel
        if p.exists():
            results.append(classify(p))

    # write classified.jsonl
    with (OUT_DIR / "classified.jsonl").open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(asdict(r), ensure_ascii=False) + "\n")

    # write review.md (the ambiguous tail)
    review = [r for r in results if r.needs_review]
    with (OUT_DIR / "review.md").open("w", encoding="utf-8") as f:
        f.write(f"# Classifier review queue ({len(review)} of {len(results)})\n\n")
        f.write("Notes needing an LLM tie-break (low confidence or weak-label "
                "disagreement). Resolved by the agent during /process-notes.\n\n")
        for r in review:
            f.write(f"- `{r.path}` -> **{r.type}** ({r.confidence}) | {r.reason}\n")

    # summary
    by_type: dict[str, int] = {}
    by_conf = {"high": 0, "medium": 0, "low": 0}
    for r in results:
        by_type[r.type] = by_type.get(r.type, 0) + 1
        if r.confidence >= HIGH:
            by_conf["high"] += 1
        elif r.confidence >= MEDIUM:
            by_conf["medium"] += 1
        else:
            by_conf["low"] += 1
    print(f"Classified {len(results)} notes")
    print(f"Confidence: high={by_conf['high']} medium={by_conf['medium']} "
          f"low/review={by_conf['low']}")
    for t in sorted(by_type):
        print(f"  {t:14s} {by_type[t]}")
    print(f"Review queue: {len(review)} -> {OUT_DIR.relative_to(PROJECT)}/review.md")


if __name__ == "__main__":
    main()
