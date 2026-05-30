"""Fix Russian dangling prepositions/conjunctions in HTML.

Replaces space after short words with NBSP (U+00A0) so they don't end up at
line breaks. Operates only inside <body>, leaves CSS/scripts untouched.

Usage:
  python fix-russian-nbsp.py path/to/file.html [--quotes] [--em-dash]

Flags:
  --quotes   replace "..." with «...» heuristically (only outside <code>/<pre>)
  --em-dash  replace `--` with `—`

Idempotent — re-running on already-fixed HTML is a no-op.
"""
import argparse
import re
import sys
from pathlib import Path

NBSP = " "

WORDS = [
    "а", "и", "в", "к", "с", "у", "о", "я",
    "на", "не", "ни", "по", "до", "за", "от", "из", "об", "во", "со", "ко",
    "же", "ли", "бы", "но", "то", "та",
    "для", "что", "как", "или", "так", "это", "эта", "эти", "тот",
    "про", "без", "над", "под", "при",
    "через", "между", "перед", "после",
]
WORDS.sort(key=len, reverse=True)

NBSP_PATTERN = re.compile(
    r"(?<![А-Яа-яЁёA-Za-z0-9])(" + "|".join(WORDS) + r")[ \t]+",
    flags=re.IGNORECASE,
)

NUM_PATTERN = re.compile(r"(\d+)[ \t]+(?=[А-Яа-яЁё])")


def fix_body_nbsp(body: str) -> str:
    body = NBSP_PATTERN.sub(lambda m: m.group(1) + NBSP, body)
    body = NUM_PATTERN.sub(lambda m: m.group(1) + NBSP, body)
    return body


def _split_text_and_tags(html: str):
    """Split HTML into (text_node, tag_or_codeblock) chunks. Even-indexed
    items are text nodes (safe to transform). Odd-indexed are HTML tags
    or <code>/<pre> blocks (must not touch — they may contain ASCII quotes
    in attributes or code samples)."""
    # Match: <code>...</code>, <pre>...</pre>, OR any single tag <...>
    pattern = re.compile(
        r"(<(?:code|pre|script|style)\b[^>]*>.*?</(?:code|pre|script|style)>|<[^>]+>)",
        flags=re.DOTALL,
    )
    return pattern.split(html)


def fix_quotes(body: str) -> str:
    """Replace ASCII «"..."» with Russian «...» — only in TEXT NODES,
    never inside HTML tags or code blocks."""
    parts = _split_text_and_tags(body)
    for i in range(0, len(parts), 2):
        # only process if there's at least one Cyrillic char nearby (heuristic)
        text = parts[i]
        # match "..." where content has Cyrillic, to avoid English-quoted strings
        text = re.sub(
            r'"([^"]*[А-Яа-яЁё][^"]*)"',
            r"«\1»",
            text,
        )
        parts[i] = text
    return "".join(parts)


def fix_em_dash(body: str) -> str:
    """Replace -- with —, lone - between spaces with —, and ensure NBSP
    before em-dash so it doesn't end up at start of line."""
    parts = _split_text_and_tags(body)
    for i in range(0, len(parts), 2):
        text = parts[i]
        text = text.replace("--", "—")
        text = re.sub(r"(?<=\s)-(?=\s)", "—", text)
        # NBSP before em-dash (replace " —" with " —")
        text = re.sub(r" +—", NBSP + "—", text)
        parts[i] = text
    return "".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("--quotes", action="store_true")
    ap.add_argument("--em-dash", action="store_true")
    args = ap.parse_args()

    if not args.path.exists():
        print(f"file not found: {args.path}", file=sys.stderr)
        return 1

    html = args.path.read_text(encoding="utf-8")
    m = re.search(r"(<body[^>]*>)(.*)(</body>)", html, flags=re.DOTALL)
    if not m:
        head = ""
        body = html
        tail = ""
    else:
        head = html[: m.start()] + m.group(1)
        body = m.group(2)
        tail = m.group(3) + html[m.end():]

    before = body.count(NBSP)
    body = fix_body_nbsp(body)
    after = body.count(NBSP)

    if args.quotes:
        body = fix_quotes(body)
    if args.em_dash:
        body = fix_em_dash(body)

    args.path.write_text(head + body + tail, encoding="utf-8")
    print(f"{args.path.name}: +{after - before} NBSP inserted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
