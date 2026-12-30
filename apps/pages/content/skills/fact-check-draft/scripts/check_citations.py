#!/usr/bin/env python3
"""Refuse to publish a draft whose citations were not retrieved, do not load,
or are not backed by a passage that appears on the cited page.

Usage: python3 check_citations.py draft.md sources.json evidence.json
Exit status 0 means every cited link passed. Anything else blocks publishing.
"""

import gzip
import http.client
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.request
import zlib
from html import unescape
from html.parser import HTMLParser

AGENT = {"User-Agent": "citation-check/1.1", "Accept-Encoding": "gzip"}
ERRORS = (OSError, ValueError, LookupError, EOFError, zlib.error, http.client.HTTPException)
ADDRESS = r"https?://(?:[^()\s<>]|\([^()\s<>]*\))+"
LINK = re.compile(rf'\]\(\s*<?({ADDRESS})|<({ADDRESS})>|href\s*=\s*["\']?\s*(https?://[^"\'\s>]+)'
                  rf"|^[ \t]*(?:(?:[>*+-]|\d+[.)])[ \t]*)*\[[^\]]+\]:\s*<?({ADDRESS})",
                  re.M | re.I)
MONEY = "$\u20ac\u00a3\u00a5\u20b9\u20a9"
NUMBER = re.compile(rf"([{MONEY}]?)\s?(\d[\d,.]*)(?:\s?(%)|\s?([{MONEY}])(?!\s?\d))?")
HIDDEN = ("script", "style", "noscript", "template", "del", "s", "strike")
INLINE = {"a", "abbr", "b", "bdi", "cite", "code", "dfn", "em", "font", "i", "ins", "kbd",
          "label", "mark", "q", "samp", "small", "span", "strong", "time", "u", "var", "wbr"}
SAME = str.maketrans({"\u2026": "...",
                      **dict.fromkeys("\u2018\u2019\u201b", "'"),
                      **dict.fromkeys("\u201c\u201d", '"'),
                      **dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2015\u2212", "-"),
                      **dict.fromkeys("\u00ad\u200b\u200c\u200d\u2060\ufeff", None)})


def norm_url(url):
    url = re.sub(r"&#?\w+;", lambda entity: unescape(entity[0]), url)
    scheme, _, rest = url.split("#", 1)[0].partition(":")
    return f"{scheme.lower()}:{rest}".rstrip("/")


def numbers(text):
    """Return each number with its currency sign, if it has one."""
    found = []
    for before, digits, percent, after in NUMBER.findall(" ".join(text.split())):
        digits = re.sub(r",(?=\d{3}(?!\d))", "", digits.rstrip(".,"))
        found.append((before or after, digits + percent))
    return found


def missing_numbers(claim, passage):
    """Which numbers in the claim does the passage lack, or give in another currency?"""
    known = numbers(passage)
    return [sign + number for sign, number in numbers(claim)
            if not any(number == n and (not sign or s in ("", sign)) for s, n in known)]


def plain(text):
    """Level out case, spacing and the style of quotes and dashes. Keep everything else."""
    return " ".join(unicodedata.normalize("NFC", text).translate(SAME).lower().split())


def unmark(text):
    """Drop Markdown marks: agents often read pages as Markdown."""
    # A list, quote or heading mark, unless it may be the sign of a number.
    marks = rf"^\s*(?:(?:[*+>-]|#{{1,6}}|\d+[.)])\s+)+(?![-+\s\d{MONEY}])"
    text = re.sub(marks, "", text, flags=re.M)
    text = re.sub(r"<(https?://[^\s>]+)>", r"\1", text)
    text = re.sub(r"(!?)\[([^\[\]]*)\](?:\((?:[^()]|\([^()]*\))*\)|\[[^\[\]]*\])",
                  lambda link: "" if link[1] else link[2], text).replace("`", "")
    for _ in range(2):  # bold and italic can be nested
        text = re.sub(r"(?<!\w)(\*\*|__|\*|_)(?=\S)(.+?)(?<=\S)\1(?!\w)", r"\2", text)
    text = re.sub(r"(?<!\w)\*\*(?=\S)|(?<=\S)\*\*(?!\w)", "", text)  # half of a pair
    return re.sub(r"\\([^\w\s])", r"\1", text)


def contains(text, passage):
    """Is the passage in the text, as written or without its Markdown marks?"""
    return any(re.search(r"[^\W_]", form) and matches(text, form)
               for form in (passage, unmark(passage)))


def matches(text, passage):
    """Ignore spacing, but not a longer word or number: "costs $5" is not in
    "costs $5.99", nor "refundable" in "non-refundable"."""
    parts = re.findall(r"\w+|[^\w\s]", plain(passage).strip().rstrip("."))
    before, after = r"(?<!\w)(?<!\w-)", r"(?!\w)"
    if parts[0][0].isdigit():
        before = rf"(?<![\w.,{MONEY}-])(?<![{MONEY}]\s)"
    if parts[-1][0].isdigit():
        after = rf"(?!\w|\s*[.,:/]\d|-\d|\s*%|\s?[{MONEY}](?!\s?\d))"
    pattern = r"\s*".join(map(re.escape, parts))
    pattern = re.sub(r"(?<=\d)\\s\*(?=\d)", r"\\s+", pattern)  # "1 5" is not "15"
    return bool(re.search(before + pattern + after, text))


class PageText(HTMLParser):
    """Collect visible text. Tags such as <b> do not split a word; the others do."""

    def __init__(self):
        super().__init__()
        self.pieces, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in HIDDEN
        self.pieces.append("" if tag in INLINE else " ")

    def handle_endtag(self, tag):
        if tag in HIDDEN and self.skip:
            self.skip -= 1
        self.pieces.append("" if tag in INLINE else " ")

    def handle_data(self, data):
        if not self.skip:
            self.pieces.append(data)


def fetch_text(url):
    request = urllib.request.Request(url, headers=AGENT)
    with urllib.request.urlopen(request, timeout=20) as response:
        if "html" not in response.headers.get("Content-Type", "").lower():
            raise ValueError("not an HTML page")
        body = response.read()
        if body[:2] == b"\x1f\x8b":
            body = gzip.decompress(body)
        elif response.headers.get("Content-Encoding", "identity").lower() not in ("identity", ""):
            raise ValueError("compressed in a way this script does not read")
        declared = re.search(rb"<meta[^>]*charset=[\"']?([\w-]+)", body[:2048], re.I)
        charset = (response.headers.get_content_charset()
                   or (declared and declared[1].decode()) or "utf-8").lower()
        charset = "cp1252" if charset in ("iso-8859-1", "latin-1", "latin1") else charset
    page = PageText()
    page.feed(body.decode(charset, "replace"))
    page.close()
    return plain("".join(page.pieces))


def main(draft_path, sources_path, evidence_path):
    draft = open(draft_path, encoding="utf-8-sig").read()
    cited = {norm_url(next(g for g in m.groups() if g)) for m in LINK.finditer(draft)}
    retrieved = {norm_url(s["url"]) for s in json.load(open(sources_path, encoding="utf-8"))}
    evidence = json.load(open(evidence_path, encoding="utf-8"))
    problems = 0

    for url in sorted(cited):
        rows = [r for r in evidence if norm_url(r["url"]) == url]
        if url not in retrieved:
            print(f"FAIL {url}: cited but never retrieved in this run")
            problems += 1
            continue
        if not rows:
            print(f"FAIL {url}: cited with no evidence row")
            problems += 1
            continue
        try:
            page = fetch_text(url)
        except urllib.error.HTTPError as error:
            status = "FAIL" if error.code in (404, 410) else "UNCHECKED"
            print(f"{status} {url}: HTTP {error.code}")
            problems += 1
            continue
        except ERRORS as error:
            print(f"UNCHECKED {url}: {error}; open it yourself")
            problems += 1
            continue
        for row in rows:
            missing = missing_numbers(row["claim"], unmark(row["passage"]))
            if not contains(page, row["passage"]):
                print(f"FAIL {url}: passage not on page for: {row['claim'][:60]}")
                problems += 1
            elif missing:
                print(f"FAIL {url}: claim numbers {missing} not in passage")
                problems += 1
            else:
                print(f"OK {url}: {row['claim'][:60]}")

    if not cited:
        print("NOTE no links found in the draft, so nothing was checked")
        problems += len(evidence)
    for row in evidence:
        if norm_url(row["url"]) not in cited:
            print(f"NOTE {row['url']}: evidence row whose link is not in the draft")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(*sys.argv[1:]))
