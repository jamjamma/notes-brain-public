"""Shared helpers for notes-brain: HTML->markdown, secret scrubbing, text
normalization. Standard library only, so it runs on the system Python 3.9
with no install step.

Immutable by contract: every function returns a new string and never
mutates its input.
"""

import re
import unicodedata
from html.parser import HTMLParser

# ---------------------------------------------------------------------------
# Secret scrubbing
# ---------------------------------------------------------------------------

REDACTION = "[REDACTED-SECRET]"

# Ordered, specific-first. Each pattern matches a credential-shaped string.
SECRET_PATTERNS = [
    re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),          # Anthropic
    re.compile(r"sk-[A-Za-z0-9]{20,}"),                  # OpenAI-style
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),           # GitHub tokens
    re.compile(r"AKIA[0-9A-Z]{16}"),                     # AWS access key id
    re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),              # Google API key
    re.compile(r"xox[baprs]-[A-Za-z0-9\-]{10,}"),        # Slack
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),  # JWT
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{20,}"),  # bearer header
]


def scrub_secrets(text):
    """Return text with credential-shaped substrings redacted.

    A backstop, not a vault: it catches known key formats so they never
    reach git. Notes that merely *mention* the word 'password' are left
    alone; only key-shaped tokens are redacted.
    """
    out = text
    for pat in SECRET_PATTERNS:
        out = pat.sub(REDACTION, out)
    return out


def contains_secret(text):
    """True if any known credential pattern is present (pre-scrub check)."""
    return any(pat.search(text) for pat in SECRET_PATTERNS)


# ---------------------------------------------------------------------------
# Text normalization
# ---------------------------------------------------------------------------

# HTML entities that leaked into the older static iCloud export (already
# markdown there, so html.parser never sees them on the seed path).
_ENTITIES = {
    "&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">",
    "&#39;": "'", "&quot;": '"', "&hellip;": "...", "&mdash;": ",",
}

_SMART = {
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": ",", "—": ",",  # en/em dash -> comma (house rule: no dashes)
    "￼": "",                  # object replacement char (orphaned attachments)
    " ": " ",                 # non-breaking space
}


def normalize_text(text):
    """NFC-normalize, straighten smart quotes, remove dashes and note cruft.

    Korean and other scripts pass through unchanged. Reflection markers
    (s/w:, n/w:, w:) are never altered here because we only touch quote and
    dash characters, not letters.
    """
    out = unicodedata.normalize("NFC", text)
    for bad, good in _SMART.items():
        out = out.replace(bad, good)
    for bad, good in _ENTITIES.items():
        out = out.replace(bad, good)
    # collapse 3+ blank lines to a single blank line
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def split_frontmatter(text):
    """Return (frontmatter dict, body). Shared by the classifier and handlers
    so they parse seed notes the same way. Only flat `key: value` lines are
    read; nested YAML is out of scope for these notes.
    """
    fm = {}
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].splitlines():
                if ":" in line:
                    k, _, v = line.partition(":")
                    fm[k.strip()] = v.strip().strip('"')
            body = text[end + 4:].lstrip("\n")
    return fm, body


def first_title(body, fallback="untitled"):
    """First non-empty, de-hashed line of a body, as a title."""
    for line in body.splitlines():
        s = line.strip().lstrip("#").strip()
        if s:
            return s
    return fallback


def slugify(name, maxlen=60):
    """Filesystem-safe, human-readable slug. Keeps Korean letters."""
    s = unicodedata.normalize("NFC", name).strip().lower()
    s = re.sub(r"^[\s\-•‣◦￼]+", "", s)  # leading bullets/cruft
    s = re.sub(r"[^\w가-힣]+", "-", s, flags=re.UNICODE)  # word chars + Hangul
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return (s[:maxlen].rstrip("-")) or "untitled"


# ---------------------------------------------------------------------------
# HTML -> Markdown (Apple Notes flavored)
# ---------------------------------------------------------------------------

class _NotesHTMLToMarkdown(HTMLParser):
    """Converts the small HTML subset Apple Notes emits via AppleScript.

    Apple Notes bodies use <div> blocks, <h1>-<h6>, <br>, <b>/<i>, and
    <ul>/<ol>/<li> (including class="checklist" and "Apple-dash-list").
    We map those to markdown and ignore everything else.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._list_stack = []      # 'ul' or 'ol'
        self._ol_counter = []
        self._in_li = False
        self._heading = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("div", "p"):
            self._nl()
        elif tag == "br":
            self.parts.append("\n")
        elif re.fullmatch(r"h[1-6]", tag):
            self._heading = int(tag[1])
            self._nl()
            self.parts.append("#" * self._heading + " ")
        elif tag in ("b", "strong"):
            self.parts.append("**")
        elif tag in ("i", "em"):
            self.parts.append("*")
        elif tag in ("ul", "ol"):
            self._list_stack.append(tag)
            self._ol_counter.append(0)
            self._nl()
        elif tag == "li":
            self._in_li = True
            self._nl()
            depth = max(0, len(self._list_stack) - 1)
            indent = "  " * depth
            if self._list_stack and self._list_stack[-1] == "ol":
                self._ol_counter[-1] += 1
                self.parts.append(f"{indent}{self._ol_counter[-1]}. ")
            else:
                self.parts.append(f"{indent}- ")

    def handle_endtag(self, tag):
        if re.fullmatch(r"h[1-6]", tag):
            self._heading = 0
            self.parts.append("\n")
        elif tag in ("b", "strong"):
            self.parts.append("**")
        elif tag in ("i", "em"):
            self.parts.append("*")
        elif tag in ("ul", "ol"):
            if self._list_stack:
                self._list_stack.pop()
                self._ol_counter.pop()
        elif tag == "li":
            self._in_li = False

    def handle_data(self, data):
        self.parts.append(data)

    def _nl(self):
        if self.parts and not self.parts[-1].endswith("\n"):
            self.parts.append("\n")

    def get_markdown(self):
        return "".join(self.parts)


def html_to_markdown(html):
    """Convert an Apple Notes HTML body to markdown text."""
    parser = _NotesHTMLToMarkdown()
    parser.feed(html)
    md = parser.get_markdown()
    return normalize_text(md)
