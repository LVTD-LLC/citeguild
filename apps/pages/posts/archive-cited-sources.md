---
title: "How to Archive Your Sources Before Link Rot Breaks Your Citations"
description: "Save a copy of every page you cite, check that the copy still has your passage, and repair dead links honestly. With a tested script and survey."
published_at: "2026-12-27"
updated_at: "2026-12-31"
author: "CiteGuild"
keywords: ["prevent link rot", "archive a web page for citation", "Wayback Machine Save Page Now", "archive cited sources", "fix broken external links"]
topics: ["citation verification", "outbound links", "editorial workflows"]
related: [stop-ai-inventing-citations, find-web-page-publication-date, outbound-links-ai-writing]
howto_steps:
  - name: "Record the passage, not only the link"
    text: "For each cited page, save the address and the exact passage you rely on in evidence.json."
  - name: "Look for an archived copy with that passage"
    text: "Run archive_check.py on the file. It finds the newest Wayback Machine copy of each page and checks whether the passage is in it."
  - name: "Save what is missing"
    text: "Paste each address marked SAVE into Save Page Now while the live page still has the passage, then run the check again."
  - name: "Store the copy's address"
    text: "Keep the archived address next to the claim in your notes. Leave the article linked to the original page."
  - name: "Repair links when a source changes"
    text: "Run the check again on a schedule. Replace a link with its archived copy only when the original is gone or no longer supports the sentence."
faqs:
  - question: "How do I prevent link rot in a blog post?"
    answer: "You cannot stop other sites from moving or deleting pages. You can save a copy of each source in the Wayback Machine before you publish, check that the copy contains the passage you rely on, and store its address next to the claim. If the source disappears later, you can point the link at the copy."
  - question: "Should I link to the original page or to the archived copy?"
    answer: "Link to the original while it works and still says what you cite. It is the publisher's own page, and it can carry corrections. Switch to the archived copy when the original is gone or no longer contains the passage, and tell the reader that the link is an archived copy with its date."
  - question: "Does a page in the Wayback Machine prove my citation?"
    answer: "Only if the copy contains the passage. When we checked 77 pages that our guides cite, the newest copy lacked at least one of the sampled sentences on 19 of them. Open the copy and look for the words you rely on."
  - question: "Can I archive a page automatically?"
    answer: "Yes. The Internet Archive makes a WordPress plugin that saves the pages your posts link to, and it documents a Save Page Now API that takes keys from a free account. Either way, check the saved copy afterwards, because a finished capture can still miss text."
  - question: "What if a page cannot be archived?"
    answer: "Some sites block archiving, and some pages need a login. Keep the exact passage, the address and the date you read it in your notes, with a private copy for your own records. If the claim matters, look for a second source that can be archived."
---

*We tested the script on this page on December 27, 2026, and used it to check 91 pages that our own guides link to. Documentation was read the same day. On December 28 we updated the script to accept passages copied from a Markdown version of a page.*

To protect a citation from link rot, save the cited page in the Wayback Machine before you publish. Then check that the saved copy contains the passage you rely on. Keep the copy's address in your notes, and leave the article linked to the original until that page disappears or changes.

The middle step is easy to skip. We looked up the pages our own guides cite, and 83 of 91 already had an archived copy. That sounds safe. But for 19 of the 77 pages we could compare, the newest copy was missing at least one of the sentences we sampled from the live page. An archived copy existed. It might not have backed the citation.

This guide covers how to save a page, a script that checks the copy for your passage, a rule for writing agents, and what to do when a source is already gone.

On this page: [what link rot does to a citation](#what-breaks), [what we found](#what-we-found), [save the page](#save), [check the copy](#check), [the agent rule](#agent-rule), [repair a broken citation](#repair), [what this cannot do](#limits), and [questions](#questions).

<h2 id="what-breaks">Two ways a citation breaks</h2>

**The page disappears.** Pew Research Center sampled pages from each year between 2013 and 2023 and tried to open them in October 2023. A quarter were no longer accessible. For pages from 2013, it was [38%](https://www.pewresearch.org/data-labs/2024/05/17/when-online-content-disappears/). In the same study, 54% of Wikipedia pages had at least one reference link to a page that no longer existed.

**The page stays, but the words change.** The link works and a link checker reports no problem, yet the sentence you cited has been rewritten. Documentation, pricing pages and help centers are edited all the time, and technical articles cite them constantly.

A link checker only finds the first kind. A saved copy helps with both, if it was saved while the passage was there.

<h2 id="what-we-found">What we found on 91 pages</h2>

On December 27, 2026, we took the external pages linked from the guides on this blog, leaving out our own repositories, a placeholder address and links that already point to the archive. For each one we looked up the newest successful copy in the Wayback Machine. We then took up to five sentences from paragraphs on the live page and searched for them in that copy.

| Result | Pages |
| --- | --- |
| No archived copy | 8 |
| Copy exists, but we could not compare it | 6 |
| Copy has every sampled sentence | 58 |
| Copy lacks some of the sampled sentences | 14 |
| Copy has none of them | 5 |

Two of the six pages we could not compare refused our request. The other four had no paragraph sentences long enough to sample.

The pages with no copy were not obscure. They included a vendor's pricing page and five pages on GitHub, two of them links to source code at a fixed commit.

A recent copy was not always a match either. Half of the copies were 20 days old or newer. One page of documentation had been saved a week earlier, and that copy was missing four of the five sentences.

We opened the copies of three pages with large gaps: an OpenClaw help page, an OpenAI cookbook article and the options page of a Python library. All three copies were complete, readable pages. The text on the live page was simply different.

Our guides cite mostly documentation and vendor pages, so don't read these numbers as a rate for the web. The sampled sentences are also not the ones we cite, and a few were not part of the source at all: one was a cookie notice, and one page is a list of posts that changes with every new entry. They show how often a copy differs from the page you are reading today, which is the risk you take when you assume that "it's in the archive" is enough.

<h2 id="save">Save the page while it still says what you cite</h2>

Do this on the day you read the source. Tomorrow's copy may be of a different page.

1. **Copy the passage first.** Keep the exact words, the address and the date you read it. If everything else fails, this is what lets you or an editor search for the text later.
2. **Save the page.** Paste the address into [Save Page Now](https://web.archive.org/save). The Internet Archive says this [saves that one page](https://help.archive.org/help/save-pages-in-the-wayback-machine/), including its images and styles, and gives you a permanent address. It does not save the pages it links to. If your source is a [temporary Gemini link](/blog/gemini-grounding-api-redirect-links), open it and save the page it leads to.
3. **Open the copy and find your passage.** The archive warns that some sites prohibit crawling and that [pages built with JavaScript are often hard to archive](https://help.archive.org/help/using-the-wayback-machine/).
4. **Store the copy's address next to the claim.** An archived address contains the date and time of the capture, so it also records when the page said this.

If you publish often, there are two ways to automate the saving:

- **WordPress.** The Internet Archive's own [Wayback Machine Link Fixer](https://wordpress.org/plugins/internet-archive-wayback-machine-link-fixer/) finds the outbound links in your posts, creates a copy when none exists, and sends readers to an archived version when a page disappears. We have not tested it. Its description says it creates a copy if one isn't available, so check whether an older copy still has your passage.
- **Anything else.** Save Page Now has an [API](https://archive.org/details/spn-2-public-api-page-docs). It needs [keys from an Internet Archive account](https://archive.org/account/s3.php), and the published draft dates from 2021, so check the limits before you build on it.

Be careful with archive.today and its other domains. English Wikipedia [stopped accepting its links in 2026](https://en.wikipedia.org/wiki/Wikipedia:Archive.today_guidance), citing evidence that some archived pages had been altered and that the site used its visitors' computers in a denial-of-service attack. It is a separate service from the Wayback Machine.

<h2 id="check">Check that the copy has your passage</h2>

Save this as `archive_check.py`. It needs Python 3 and nothing else. It reads the same `evidence.json` file as our [pre-publish citation check](/blog/stop-ai-inventing-citations#evidence-rows), finds the newest successful copy of each page, and looks for your passage in the copy and on the live page.

```python
#!/usr/bin/env python3
"""Check that the Wayback Machine has a copy of each source you cite, and that
the copy contains the passage you rely on.

Usage: python3 archive_check.py evidence.json [--json]
       python3 archive_check.py draft.md [--json]
evidence.json is a list of {"url": ..., "passage": ...} rows. A Markdown draft
has no passages, so its links can only be checked for a copy.
Exit status 0 means every row is ARCHIVED. The script saves nothing.
"""

import gzip
import http.client
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zlib
from html import unescape
from html.parser import HTMLParser

AGENT = {"User-Agent": "archive-check/1.3", "Accept-Encoding": "gzip"}
ERRORS = (OSError, ValueError, LookupError, EOFError, zlib.error, http.client.HTTPException)
ADDRESS = r"https?://(?:[^()\s<>]|\([^()\s<>]*\))+"
LINK = re.compile(rf'\]\(\s*<?({ADDRESS})|<({ADDRESS})>|href\s*=\s*["\']?\s*(https?://[^"\'\s>]+)'
                  rf"|^[ \t]*(?:(?:[>*+-]|\d+[.)])[ \t]*)*\[[^\]]+\]:\s*<?({ADDRESS})",
                  re.M | re.I)
MONEY = "$\u20ac\u00a3\u00a5\u20b9\u20a9"
FENCE = re.compile(r"^[ \t]*(`{3}|~{3}).*?^[ \t]*\1", re.M | re.S)
HIDDEN = ("script", "style", "noscript", "template", "del", "s", "strike")
INLINE = {"a", "abbr", "b", "bdi", "cite", "code", "dfn", "em", "font", "i", "ins", "kbd",
          "label", "mark", "q", "samp", "small", "span", "strong", "time", "u", "var", "wbr"}
SAME = str.maketrans({"\u2026": "...",
                      **dict.fromkeys("\u2018\u2019\u201b", "'"),
                      **dict.fromkeys("\u201c\u201d", '"'),
                      **dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2015\u2212", "-"),
                      **dict.fromkeys("\u00ad\u200b\u200c\u200d\u2060\ufeff", None)})
PAUSE = 5  # seconds between requests; the archive refuses connections when hurried


class ArchiveBusy(Exception):
    """The archive is refusing requests."""


class Compressed(ValueError):
    """The page is compressed in a way Python cannot open on its own."""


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


def get(url):
    """Return a page's text, content type and final address."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        raise ValueError("not an http address")
    host = parts.netloc if parts.netloc.isascii() else parts.netloc.encode("idna").decode()
    url = urllib.parse.quote(parts._replace(netloc=host).geturl(), safe="%/:=&?~#+!$,;'@()*[]")
    try:
        response = urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60)
    except urllib.error.URLError as error:
        refused = isinstance(error.reason, ConnectionRefusedError)
        if host == "web.archive.org" and (refused or getattr(error, "code", 0) == 429):
            raise ArchiveBusy from error
        raise
    with response:
        body = response.read()
        if body[:2] == b"\x1f\x8b":
            body = gzip.decompress(body)
        elif response.headers.get("Content-Encoding", "identity").lower() not in ("identity", ""):
            raise Compressed("compressed in a way this script does not read")
        kind = response.headers.get("Content-Type", "").lower()
        declared = re.search(rb"<meta[^>]*charset=[\"']?([\w-]+)", body[:2048], re.I)
        charset = (response.headers.get_content_charset()
                   or (declared and declared[1].decode()) or "utf-8").lower()
        charset = "cp1252" if charset in ("iso-8859-1", "latin-1", "latin1") else charset
        return body.decode(charset, "replace"), kind, response.geturl()


def find(address, passages):
    """Return which passages are on a page, why it was not read, and its final address."""
    try:
        try:
            html, kind, final = get(address)
        except Compressed:
            if "id_/" not in address:
                raise
            html, kind, final = get(address.replace("id_/", "/", 1))  # the archive's own view
        if "html" not in kind:
            raise ValueError(f"not an HTML page ({kind.split(';')[0] or 'no type'})")
        page = PageText()
        page.feed(html)
        page.close()
    except urllib.error.HTTPError as error:
        return [None] * len(passages), f"HTTP {error.code}", address
    except ERRORS as error:
        return [None] * len(passages), str(error) or repr(error), address
    text = plain("".join(page.pieces))
    return [contains(text, p) for p in passages], "", final


def newest_copy(url):
    """Return the time and address of the newest successful capture, or None."""
    query = urllib.parse.urlencode({"url": url, "matchType": "exact", "limit": -1,
                                    "filter": "statuscode:200", "fl": "timestamp,original"})
    line = get(f"https://web.archive.org/cdx/search/cdx?{query}")[0].strip()
    if not line:
        return None
    if not re.fullmatch(r"\d{14} \S+", line.splitlines()[-1]):
        raise ValueError("the archive sent an answer this script does not understand")
    return line.splitlines()[-1].split(" ", 1)


def judge(copy, in_copy, copy_error, on_live, live_error):
    """Turn the two readings of one passage into a verdict and the reason for it."""
    gone = live_error in ("HTTP 404", "HTTP 410")
    if in_copy:
        if gone:
            return "ARCHIVED", "the live page is gone: link the copy"
        if on_live is None:
            return "ARCHIVED", f"could not read the live page: {live_error}"
        return "ARCHIVED", "" if on_live else "the live page lacks the passage: review the link"
    if copy and in_copy is None:
        return "UNCHECKED", f"could not read the copy: {copy_error}"
    lacking = "the newest copy does not have the passage" if copy else "there is no copy"
    if on_live:
        return "SAVE", f"the live page has the passage, but {lacking}"
    if gone:
        return "LOST", f"the live page is gone and {lacking}"
    if on_live is None:
        return "UNCHECKED", f"{lacking}; could not read the live page: {live_error}"
    return "NOT FOUND", f"the live page does not have the passage and {lacking}"


def check(url, passages):
    """Return a verdict, a note and an archived address for each passage."""
    try:
        copy = newest_copy(url)
    except ERRORS as error:
        return [("UNCHECKED", f"archive lookup failed: {error}", None)] * len(passages)
    address = "https://web.archive.org/web/{}/{}".format(*copy) if copy else None
    wanted = [p for p in passages if p]
    in_copy, copy_error = [False] * len(wanted), ""
    if copy and wanted:
        time.sleep(PAUSE)
        # id_ returns the page as it was captured, without the archive's toolbar.
        in_copy, copy_error, final = find(
            "https://web.archive.org/web/{}id_/{}".format(*copy), wanted)
        # The archive may answer with a capture from another time. Report that one.
        address = re.sub(r"(/web/\d+)id_/", r"\1/", final, count=1)
    on_live, live_error, _ = find(url, wanted) if wanted else ([], "", url)
    found = iter(zip(in_copy, on_live))
    rows = []
    for passage in passages:
        if passage:
            here, live = next(found)
            rows.append((*judge(copy, here, copy_error, live, live_error), address))
        elif copy:
            rows.append(("COPY ONLY", "no passage to look for in the copy", address))
        else:
            rows.append(("SAVE", "there is no copy", None))
    return rows


def read_input(path):
    """Return each cited address with the passages that depend on it."""
    try:
        with open(path, encoding="utf-8-sig") as file:
            text = file.read()
        rows = json.loads(text) if path.endswith(".json") else None
    except (OSError, ValueError) as error:
        sys.exit(f"could not read {path}: {error}")
    cited = {}
    if rows is None:
        for match in LINK.finditer(FENCE.sub("", text)):
            url = next(g for g in match.groups() if g)
            url = re.sub(r"&#?\w+;", lambda entity: unescape(entity[0]), url)
            cited.setdefault(url.split("#", 1)[0], [None])
        return cited
    for number, row in enumerate(rows if isinstance(rows, list) else [rows], 1):
        url = row.get("url") if isinstance(row, dict) else None
        passage = row.get("passage") or "" if isinstance(row, dict) else ""
        if not isinstance(url, str) or not isinstance(passage, str):
            sys.exit(f"{path}: row {number} needs a url and a passage, both as text")
        # A passage with no words in it would match anything.
        cited.setdefault(url.split("#", 1)[0], []).append(
            passage if re.search(r"\w", passage) else None)
    return cited


def main(args):
    paths = [a for a in args if a != "--json"]
    if len(paths) != 1 or paths[0].startswith("-"):
        sys.exit(__doc__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    results, busy = [], False
    for url, passages in read_input(paths[0]).items():
        rows = [("UNCHECKED", "the archive is refusing requests: try again later", None)]
        rows *= len(passages)
        if not busy:
            time.sleep(PAUSE if results else 0)
            try:
                rows = check(url, passages)
            except ArchiveBusy:
                busy = True
        for passage, (verdict, note, address) in zip(passages, rows):
            results.append({"url": url, "passage": passage, "verdict": verdict,
                            "note": note, "archived_url": address})
            if "--json" not in args:
                print(f"{verdict:<9}  {url}")
                for line in (passage and f'"{passage[:90]}"', address, note):
                    if line:
                        print(f"           {line}")
    if "--json" in args:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    if not results:
        sys.exit("no links found")
    return 0 if all(r["verdict"] == "ARCHIVED" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

The input is a list with one row per citation. Extra fields, such as the claim, are ignored:

```json
[
  {
    "url": "https://developers.google.com/search/docs/crawling-indexing/links-crawlable",
    "passage": "Every page you care about should have a link from at least one other page on your site"
  },
  {
    "url": "https://docs.openclaw.ai/tools/mcp",
    "passage": "With Gateway hot reload enabled, the next turn uses the new definition."
  }
]
```

```bash
python3 archive_check.py evidence.json
```

This was the output on December 27, 2026:

```text
ARCHIVED   https://developers.google.com/search/docs/crawling-indexing/links-crawlable
           "Every page you care about should have a link from at least one other page on your site"
           https://web.archive.org/web/20261216162303/https://developers.google.com/search/docs/crawling-indexing/links-crawlable
SAVE       https://docs.openclaw.ai/tools/mcp
           "With Gateway hot reload enabled, the next turn uses the new definition."
           https://web.archive.org/web/20261210190812/https://docs.openclaw.ai/tools/mcp
           the live page has the passage, but the newest copy does not have the passage
```

The second page had a copy that was 17 days old. A check that only asked whether a copy exists would have passed it.

| Verdict | What it means | What to do |
| --- | --- | --- |
| `ARCHIVED` | The newest copy contains the passage | Store the archived address. Read the note: it tells you when the live page is gone, unreadable or lacks the passage |
| `SAVE` | The live page has the passage, but there is no copy, or the newest one lacks it. In a draft: there is no copy | Save the page now, then run the check again. A new capture can take hours to appear |
| `NOT FOUND` | The passage is neither on the live page nor in the newest copy | Check the wording. If it was right when you read it, look through older copies |
| `LOST` | The live page is gone, and there is no copy, or the newest one lacks the passage | Look through older copies if there are any, or find another source |
| `COPY ONLY` | A copy exists, but you gave no passage to look for | Add the passage, or open the copy yourself. Links in a Markdown draft never get further than this |
| `UNCHECKED` | The archive or the page could not be read | Open it yourself, and save it if there is no copy. This is not a pass |

Each passage gets its own verdict, so two citations of the same page can differ. The exit status is `0` only when every row is `ARCHIVED`. Add `--json` to get the results in a form you can store.

You can also pass a Markdown draft instead of the JSON file to see which of its links have a copy. It reads inline and reference links, links in angle brackets and `href` attributes. It skips fenced code blocks and addresses written as plain text.

Two practical points:

- **It is slow on purpose.** When we sent requests faster, the archive began refusing our connections. The script waits five seconds between sources, and stops asking when the archive refuses.
- **It never saves anything.** Saving puts a public copy in someone else's archive, so that step stays with you.

<h2 id="agent-rule">Give your writing agent an archive rule</h2>

An agent that finds an archived address will tend to treat the job as done. The rule has to name the passage. Put this in `AGENTS.md`, `CLAUDE.md` or your system prompt:

```markdown
## Archived sources

- For every cited page, record the address, the exact passage and the date
  you read it in evidence.json before you write the sentence.
- After the last edit, run: python3 archive_check.py evidence.json
- For each SAVE row, list the address and ask a person to save the page.
  Do not report a page as archived until the check says ARCHIVED.
- Never write an archived address from memory or build one by hand. Use only
  addresses the script printed.
- Link the article to the original page. Link to an archived copy only when
  the original is gone or no longer has the passage, and say so in the text.
- Only ARCHIVED is a pass. Report every other verdict and every note.
```

The ban on hand-built addresses matters. An archived address follows an obvious pattern, so a model can easily produce one that looks right for a capture that was never made.

<h2 id="repair">Repair a citation that is already broken</h2>

Work through these in order:

1. **Look for the page's new address.** Search the site for the title or for your passage. A moved page is still the best source, and its owner may have forgotten a redirect.
2. **Open copies from around the day you read it.** Go to `web.archive.org/web/*/` followed by the address to see every capture. The newest copy may be a redirect, an error page or a rewritten version.
3. **Find the passage before you link.** An archived page with the right title and the wrong text does not support your sentence.
4. **Say what the link is.** For example: "Acme's pricing page listed three plans on March 4, 2026 (archived copy)." A reader should not have to guess that they are looking at an old page.
5. **If no copy has the passage, change the sentence.** Find another source, narrow the claim or remove it. Don't keep the dead link as decoration.

Don't replace every link with an archived one in advance. A live page can carry corrections, and a citation about what a product does today should lead to the page that is maintained. Whether the replacement helps depends on your sentence. "The guide recommends" needs the current page. "The guide recommended in March" is better served by the copy from March.

Run the check again every few months on the articles that matter most, and read the notes as well as the verdicts. A source can be `ARCHIVED` while its live page no longer says what you cite. Start with pages that cite pricing, limits and version-specific behavior.

<h2 id="limits">What an archived copy cannot do</h2>

- **It is not guaranteed to stay.** Site owners can ask the Internet Archive to exclude their pages. For claims you may have to defend, keep a private copy for your own records as well. Don't republish it.
- **It does not prove that the source is right.** It shows what the page said at that time.
- **It may be a poor copy.** The script reads the page's HTML and does not run JavaScript. Text that appears only after scripts run is reported as missing, even if you can see it in a browser. PDFs are reported as `UNCHECKED`.
- **It compares words, not meaning.** Numbers, currency signs and punctuation have to match. Spacing, capitals, common Markdown marks and the style of quotes and dashes don't. A passage that starts in the middle of a sentence can match a page that says "not" just before it.
- **A match can be accidental.** A passage of two or three common words may appear anywhere on the page. Record a full sentence.
- **It can report text as missing when you can see it.** Joined tags or a footnote number in the middle of a passage can cause this. It also counts text that is hidden on the page. Open the page when a verdict surprises you.
- **The script reads only the newest successful copy.** An older one may have your passage, so `NOT FOUND` and `LOST` are a reason to look, not a final answer.

If you need to know when a page first appeared, use the archive the other way round: see [how to find a page's publication date](/blog/find-web-page-publication-date#archive-test).

<h2 id="where-citeguild-fits">Where CiteGuild fits</h2>

CiteGuild helps a writing agent find articles from participating publishers. It does not archive them for your readers, and it removes an article from search after the publisher takes it down. If you cite one, save it like any other source. [Checking what the article supports](/blog/find-sources-ai-writing#check-support) comes first either way.

<h2 id="questions">Questions</h2>

### How do I prevent link rot in a blog post?

You cannot stop other sites from moving or deleting pages. You can save a copy of each source in the Wayback Machine before you publish, check that the copy contains the passage you rely on, and store its address next to the claim. If the source disappears later, you can point the link at the copy.

### Should I link to the original page or to the archived copy?

Link to the original while it works and still says what you cite. It is the publisher's own page, and it can carry corrections. Switch to the archived copy when the original is gone or no longer contains the passage, and tell the reader that the link is an archived copy with its date.

### Does a page in the Wayback Machine prove my citation?

Only if the copy contains the passage. When we checked 77 pages that our guides cite, the newest copy lacked at least one of the sampled sentences on 19 of them. Open the copy and look for the words you rely on.

### Can I archive a page automatically?

Yes. The Internet Archive makes a WordPress plugin that saves the pages your posts link to, and it documents a Save Page Now API that takes keys from a free account. Either way, check the saved copy afterwards, because a finished capture can still miss text.

### What if a page cannot be archived?

Some sites block archiving, and some pages need a login. Keep the exact passage, the address and the date you read it in your notes, with a private copy for your own records. If the claim matters, look for a second source that can be archived.
