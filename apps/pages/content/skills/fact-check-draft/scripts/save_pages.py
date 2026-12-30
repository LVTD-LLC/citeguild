#!/usr/bin/env python3
"""Save the text of every page a draft links to, so it can be read in full.

Usage: python3 save_pages.py draft.md [folder]
Writes one text file per link and a sources.json list to the folder
(.fact-check by default), and prints which file belongs to which link.
"""

import json
import pathlib
import re
import sys

import check_citations as check


class Lines(check.PageText):
    """The same visible text as the citation check, with one line per block."""

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        self.pieces.append("" if tag in check.INLINE else "\n")

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        self.pieces.append("" if tag in check.INLINE else "\n")

    def handle_data(self, data):
        # A line break inside a paragraph would hide a sentence from a search.
        super().handle_data(" ".join(re.split(r"\s+", data)))


def tidy(text):
    lines = (" ".join(line.split()) for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def main(draft_path, folder=".fact-check"):
    # Read pages exactly as the citation check does, but keep capitals and lines.
    check.PageText, check.plain = Lines, tidy
    draft = pathlib.Path(draft_path).read_text(encoding="utf-8-sig")
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("page-*.txt"):
        old.unlink()
    urls = dict.fromkeys(
        check.norm_url(next(g for g in m.groups() if g)) for m in check.LINK.finditer(draft)
    )
    sources = []
    for number, url in enumerate(urls, 1):
        try:
            text = check.fetch_text(url)
        except check.ERRORS as error:
            print(f"NOT READ {url}: {error}")
            continue
        if len(text.split()) < 50:
            print(f"NOT READ {url}: almost no text, the page may need JavaScript")
            continue
        path = folder / f"page-{number:02}.txt"
        path.write_text(text + "\n", encoding="utf-8")
        sources.append({"url": url, "file": path.as_posix()})
        print(f"{path.as_posix()} {url} ({len(text.split())} words)")
    (folder / "sources.json").write_text(json.dumps(sources, indent=2), encoding="utf-8")
    print(f"{len(sources)} of {len(urls)} linked pages saved")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:])
