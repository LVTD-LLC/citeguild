---
title: "How to Stop an AI Writing Agent From Inventing Citations"
description: "Keep a list of what your agent retrieved, record the passage behind each link, and run a pre-publish check that blocks invented or drifted citations."
published_at: "2026-12-14"
updated_at: "2026-12-31"
author: "CiteGuild"
keywords: ["stop AI from making up citations", "AI fake citations", "AI agent invented sources", "verify AI citations before publishing"]
topics: ["AI writing agents", "citation verification", "editorial workflows"]
related: [claude-fact-check-skill, outbound-links-ai-writing, archive-cited-sources]
howto_steps:
  - name: "Record every source the agent retrieves"
    text: "Before drafting, append each page the agent actually fetched or found to sources.json, with its URL and title. Links that are not in this file may not be cited."
  - name: "Write one evidence row per citation"
    text: "For every cited link, add a row to evidence.json with the claim, the URL and a passage copied word for word from the page."
  - name: "Give the agent a no-source rule"
    text: "Tell the agent to cite only URLs from sources.json, to copy a supporting passage for each, and to narrow or remove a claim it cannot support."
  - name: "Run the pre-publish check"
    text: "Run check_citations.py on the final draft. It fails links that were never retrieved, have no evidence row, return 404, quote a passage that is not on the page or state a number the passage does not contain."
  - name: "Fix or remove every failure"
    text: "Replace, narrow or delete each failing claim, have a person open any page the script could not check, and run the check again after the last edit."
faqs:
  - question: "Why does an AI agent make up citations?"
    answer: "A language model writes a citation the same way it writes any other text: it predicts what should come next. If nothing in the workflow limits it to pages it actually retrieved, it can produce a plausible title, author or URL that does not exist, or attach a real link to a claim the page does not make."
  - question: "Does telling the agent to only cite real sources stop invented citations?"
    answer: "It helps, but an instruction is not a check. The agent that wrote the citation is the wrong party to certify it. Keep a list of retrieved sources and check the finished draft against that list and the live pages before publishing."
  - question: "Does retrieval-augmented generation solve fabricated citations?"
    answer: "No. Retrieval reduces invented sources but does not remove misstatements. A preregistered Stanford evaluation published in 2024 found that retrieval-based legal research tools from LexisNexis and Thomson Reuters each hallucinated between 17% and 33% of the time. Check the finished draft whatever the pipeline."
  - question: "Can the check run without CiteGuild?"
    answer: "Yes. The script uses only the Python standard library and works with sources from any tool. CiteGuild is one optional retrieval source for articles from participating publishers; its JSON results can be appended to the same sources file."
  - question: "What should the agent do when no source supports a claim?"
    answer: "Narrow the claim to what a retrieved source does support, mark it for a person to research, or remove it. Do not attach a related page so that the sentence looks verified."
---

*Sources were checked on December 14, 2026. The check script was updated and tested again on December 31, 2026: see [what changed](#script-update).*

An AI writing agent can invent a citation in two ways. It can cite a source that does not exist or that it never read. More often, it links a real page and then misstates it: the wrong number, the wrong year, "experimental" turned into "default." Both look identical in a draft. Every sentence has a link, so the draft looks well sourced.

Better prompting does not stop this. A pipeline step does: keep a record of what the agent actually retrieved, require a quoted passage for every link, and block publishing until a script has checked both against the live pages. This guide gives you that step: two small files, an agent rule, and a copyable pre-publish check that uses only the Python standard library.

On this page: [why it happens](#why-it-happens), [the three records](#three-records), [record what was retrieved](#record-sources), [write evidence rows](#evidence-rows), [the agent rule](#agent-rule), [the pre-publish check](#pre-publish-check), [reading the results](#reading-results), [what changed](#script-update), [what it cannot catch](#limits), and [questions](#questions).

<h2 id="why-it-happens">Why agents invent and drift citations</h2>

A language model does not look a citation up. It writes the citation the way it writes the rest of the sentence, by predicting likely text. Without a constraint, a plausible author, title or URL is as easy to produce as a real one.

Giving the agent real documents helps, but it does not finish the job. In a [preregistered evaluation published in 2024](https://arxiv.org/abs/2405.20362), Stanford researchers found that AI legal research tools from LexisNexis and Thomson Reuters, which retrieve real documents before answering, each hallucinated between 17% and 33% of the time. That is fewer errors than a general-purpose chatbot made in the same study, not zero.

The surviving errors are often drift rather than invention. In [a write-up on DEV](https://dev.to/deepakrodeai/how-i-stopped-my-research-agent-from-inventing-its-sources-1i8j), a developer who builds research agents describes a six-claim test article about Python releases where every claim linked an official python.org page and three of the six misstated the page they linked. The links were right; the details were not. The fix described there includes two ideas this guide also uses: the checker fetches the cited page itself instead of trusting a quote, and it compares the numbers in each claim with the quoted text.

Model-level features narrow the problem when you control the API call. Anthropic's [citations feature](https://platform.claude.com/docs/en/build-with-claude/citations) returns the exact passages that support each claim, but only from the documents or search results you pass in with the request. Many writing agents instead browse, search and edit across a long session, so you still need a check on the finished draft.

<h2 id="three-records">The three records</h2>

The method needs three files for each article:

| File | Who writes it | What it holds |
| --- | --- | --- |
| `sources.json` | The retrieval steps, as they run | Every page the agent actually fetched or found in this run: URL, title, and how it was found |
| `evidence.json` | The writing agent, while drafting | One row per cited claim: the claim, the URL, and a passage copied word for word from that page |
| `draft.md` | The writing agent | The article, with inline Markdown links |

The rule that ties them together: a link may appear in the draft only if its URL is in `sources.json` and it has a row in `evidence.json` whose passage is on the live page.

Keep `sources.json` append-only and written by the retrieval steps rather than by the model's prose. If a URL enters the list only because a tool returned it, an invented URL has no way in.

<h2 id="record-sources">1. Record every source the agent retrieves</h2>

Start the file before the agent writes anything:

```json
[
  {"url": "https://docs.python.org/3/whatsnew/3.12.html", "title": "What's New In Python 3.12", "found_via": "fetch"}
]
```

Append to it from every retrieval route the agent uses: a web fetch, a documentation lookup, a search API. Extra fields such as `found_via` are ignored by the check, so record whatever helps an editor reconstruct the research. Record the page's own address: a search tool built on Gemini may return a [temporary Google link](/blog/gemini-grounding-api-redirect-links) that stops working.

If you are a CiteGuild member, a search response from the REST API can be appended directly. Each result's `canonical_url` becomes a source entry. This uses curl and [jq](https://jqlang.org/), and the field names follow the v1 search response:

```bash
curl -sS https://citeguild.com/api/v1/search \
  -H "Authorization: Bearer $CITEGUILD_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"query": "How do teams stop losing retries after moving a job queue to Postgres?", "limit": 5}' \
  | jq '[.results[] | {url: .canonical_url, title, found_via: "citeguild"}]' > citeguild-sources.json
jq -s 'add' sources.json citeguild-sources.json > sources.tmp && mv sources.tmp sources.json
```

A search result is a candidate to read, not evidence. It belongs in `sources.json` because the agent retrieved it; it reaches the draft only after someone has opened it and copied a supporting passage. The [source-selection guide](/blog/find-sources-ai-writing#check-support) covers how to decide whether a page supports a claim.

<h2 id="evidence-rows">2. Write one evidence row per citation</h2>

For every link in the draft, the agent adds a row:

```json
[
  {
    "claim": "Inlined comprehensions run up to two times faster",
    "url": "https://docs.python.org/3/whatsnew/3.12.html",
    "passage": "This speeds up execution of a comprehension by up to two times."
  }
]
```

Three rules keep the rows useful:

- **The passage is copied, not paraphrased.** The check matches it against the page text. Capitals, spacing, common Markdown marks and the style of quotes and dashes don't matter. Words, numbers, currency signs and other punctuation do. From a Markdown table, copy the text of one cell, not the whole row.
- **The claim states every number the passage must support.** If the claim says "up to two times" and the passage says the same, it passes. If the claim says "3x" and the passage says "two times," it fails. So does a claim of $29 with a passage that says €29.
- **One claim can have several rows,** and one URL can support several claims. Each row is checked on its own.

The number rule is deliberately strict. A version number that appears in the page title but not in your quoted sentence will fail the row. Quote a longer passage that includes it, or leave that number out of the claim field. A false alarm takes a minute to clear; a wrong number in a published article can stay there for months.

<h2 id="agent-rule">3. Give the agent a no-source rule</h2>

Put the rule where your agent reads standing instructions: `AGENTS.md` for Codex, `CLAUDE.md` for Claude Code, or the system prompt of your own pipeline.

```markdown
## Citations

- Cite only URLs that appear in sources.json. Never write a URL from memory.
- For every link you add, append a row to evidence.json with the claim, the URL
  and a passage copied word for word from the page you read.
- If no retrieved source supports a claim, narrow the claim to what a source
  does support, mark it [NEEDS SOURCE], or remove it. Do not attach a related
  page so the sentence looks verified.
- After the final edit, run: python3 check_citations.py draft.md sources.json evidence.json
  Do not report the article as ready until it exits with status 0.
```

The rule makes invented links unnecessary. The check makes them fail. Keep both: the agent that wrote a citation is the wrong party to certify it.

<h2 id="pre-publish-check">4. Run the pre-publish check</h2>

Save this as `check_citations.py`. It needs Python 3 and nothing else.

```python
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
import urllib.parse
import urllib.request
import zlib
from html import unescape
from html.parser import HTMLParser

AGENT = {"User-Agent": "citation-check/1.2", "Accept-Encoding": "gzip"}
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


def full_url(url):
    """The address as written, without its #fragment."""
    url = re.sub(r"&#?\w+;", lambda entity: unescape(entity[0]), url)
    scheme, _, rest = url.split("#", 1)[0].partition(":")
    return f"{scheme.lower()}:{rest}"


def norm_url(url):
    """The address in the form used to compare links. Do not open this one."""
    return full_url(url).rstrip("/")


def cited_links(draft):
    """Map each cited address, as compared, to every form of it to open."""
    links = {}
    for match in LINK.finditer(draft):
        url = next(group for group in match.groups() if group)
        forms = links.setdefault(norm_url(url), [])
        if full_url(url) not in forms:
            forms.append(full_url(url))
    return links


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


def ascii_url(url):
    """Addresses may hold letters such as \u00e9, but a request can only send ASCII."""
    parts = urllib.parse.urlsplit(url)
    if not parts.netloc.isascii():
        host, colon, port = parts.netloc.partition(":")
        parts = parts._replace(netloc=host.encode("idna").decode() + colon + port)
    return urllib.parse.quote(parts.geturl(), safe="%/:=&?~#+!$,;'@()*[]")


def fetch_text(url):
    request = urllib.request.Request(ascii_url(url), headers=AGENT)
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
    cited = cited_links(draft)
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
            pages = [fetch_text(address) for address in cited[url]]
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
            if not all(contains(page, row["passage"]) for page in pages):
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
```

Run it after the last edit, not after the first draft. Rewrites are where a careful claim turns into a stronger one.

```bash
python3 check_citations.py draft.md sources.json evidence.json
```

It reads inline and reference links, links in angle brackets and `href` attributes. An address written as plain text is not checked. Relative links to your own site are ignored. An absolute link to your own site counts as a citation, so either make it relative or treat it like any other source. A `#fragment` is stripped before matching, so a link to a section matches the page's entry in `sources.json`.

In a pipeline, use the exit status: `0` means every cited link passed, anything else stops the publish step. Run it as the final gate in CI, in a pre-commit hook, or as the last instruction in the agent's task. In n8n, a Code node can do a simpler version of this check: our [n8n guide](/blog/n8n-blog-writing-sources#check-links) stops the run when a draft links to a page no search returned.

If the draft already exists and nobody kept these records, use our [Claude fact-check skill](/blog/claude-fact-check-skill). It saves the cited pages, writes the evidence rows for the claims they support and runs this script.

<h2 id="reading-results">5. Read the results and fix each failure</h2>

Each cited link produces one line per evidence row:

| Result | What it means | What to do |
| --- | --- | --- |
| `FAIL … cited but never retrieved in this run` | The URL is not in `sources.json`. It may be invented, remembered from training data, or retrieved in an earlier session. | Retrieve and read it now, or delete the link and narrow the claim. |
| `FAIL … cited with no evidence row` | A real retrieved page is linked, but nobody recorded what it supports. | Open the page and add a row, or remove the link. |
| `FAIL … HTTP 404` | The page is gone or the URL is wrong. | Find the current URL or [an archived copy that still has the passage](/blog/archive-cited-sources#repair), or remove the claim. |
| `FAIL … passage not on page` | The quoted text is not on the live page. The quote may be paraphrased, invented or out of date. | Copy the passage again from the page, or treat the claim as unsupported. |
| `FAIL … claim numbers [...] not in passage` | The claim states a number the passage does not, or gives it with another currency sign. This is the common drift case. | Correct the number, or quote a passage that contains it. |
| `UNCHECKED …` | The page blocked the request, timed out, returned an error other than 404, or is not HTML (a PDF, for example). | A person opens the page and checks the passage. Do not treat it as a pass. |
| `NOTE … not in the draft` | An evidence row's link was removed during editing. | Delete the stale row or restore the link. |

If the script finds no links in the draft, it says that nothing was checked. It then blocks publishing when `evidence.json` has rows, and passes when that file is empty too.

`UNCHECKED` blocks publishing on purpose. A check that could not run is not a check that passed. Some sites refuse requests that do not come from a browser, and some publish their best evidence as PDFs. Both need a human pass, recorded in the evidence row.

<h2 id="script-update">What changed in the script</h2>

If you copied the script before December 31, 2026, replace it.

**December 31.** Earlier versions removed the slash at the end of an address before opening the page. On a site that needs the slash, a good link was reported as `HTTP 404`. They also could not open an address with a letter such as é in it, and reported it as `UNCHECKED`. Pages are now opened at the address in your draft.

**December 28.** The first version ignored punctuation when it looked for a passage, and that included symbols that carry the meaning. A quoted price of $29 passed on a page that said €29, "-5%" passed as "+5%," and `!=` passed as `=`. Links written in reference style (`[text][1]`) or with single quotes around the `href` were skipped without a warning.

The first version also rejected good quotes. Agents often read a page as Markdown, so a copied passage can contain link addresses, asterisks and backticks that are not in the page's text. We converted 86 pages that our guides cite to Markdown and sampled 998 sentences from them, up to 12 per page. The first version found 895 of those sentences on their own pages. The current one finds 974. More than half of the 24 it misses are table rows.

<h2 id="limits">What the check cannot catch</h2>

The script proves three narrow things: the agent retrieved the page, the quoted words are on it, and the claim's numbers are in the quote. It does not prove that the passage supports the claim. Several mistakes pass all three tests:

- **A real quote taken out of context.** The passage is on the page, but the next sentence limits it to one version, region or test setup.
- **A claim that says more than the quote.** "Can reduce" in the passage becomes "reduces" in the draft. Wording changes like this have no number to catch.
- **A changed unit.** The script compares a claim's digits, percent signs and the currency signs $, €, £, ¥, ₹ and ₩. It does not notice a claim that turns "5 million" into "5 billion," "29 euros" or "€25-29" into "$29," or "-5%" into "5%."
- **A weak source.** The page exists and says what you quoted, but it is an unsourced summary of someone else's study. Trace it back to the [original evidence](/blog/find-sources-ai-writing#trace-original-evidence).
- **Pages rendered by JavaScript.** If the text is not in the HTML the server returns, the passage will not be found. Confirm by hand and note it in the row.
- **Pages that changed after you read them.** The check compares against today's page. Record the date you read it, and [check that an archived copy has your passage](/blog/archive-cited-sources#check) when the claim matters. That script reads the same `evidence.json`. The page's own dates need care too: see [how to find a page's publication date](/blog/find-web-page-publication-date#where-dates-live).

Use the script to remove the mechanical failures so that an editor's time goes to these judgment calls. The [review after the last rewrite](/blog/find-sources-ai-writing#review-before-publishing) in the source-selection guide lists the editorial checks that still apply.

The check also ignores how a link is written. A companion [link check for Markdown drafts](/blog/outbound-links-ai-writing#link-check) flags generic anchor text, homepage citations, chained links and tracking parameters. Neither script looks for codes such as `oaicite` or `turn0search0`, which mark a citation that never became a link: see [what AI citation codes mean](/blog/ai-citation-markers#what-each-code-means).

<h2 id="where-citeguild-fits">Where CiteGuild fits</h2>

CiteGuild is one retrieval route, not a verifier. It indexes articles that members publish on their own sites and returns relevant candidates to writing agents through [MCP or the API](/blog/find-sources-ai-writing#search-with-mcp). Results carry a `canonical_url`, a title and an excerpt, so they slot into `sources.json` like any other retrieved page. The check above treats them the same way: a member article has to be opened, quoted and matched before it can stay in the draft.

It does not help when the claim needs an official specification, a scholarly record or a news report, and it never inserts a link for you. For choosing between source tools by job, see [which MCP server to use for each kind of source](/blog/mcp-servers-for-finding-sources). If you write with a coding agent, the [Claude Code](/blog/claude-code-blog-sources) and [Codex](/blog/codex-writing-sources) guides show where the source step goes in those workflows.

<h2 id="questions">Questions</h2>

### Why does an AI agent make up citations?

A language model writes a citation the same way it writes any other text: it predicts what should come next. If nothing in the workflow limits it to pages it actually retrieved, it can produce a plausible title, author or URL that does not exist, or attach a real link to a claim the page does not make.

### Does telling the agent to only cite real sources stop invented citations?

It helps, but an instruction is not a check. The agent that wrote the citation is the wrong party to certify it. Keep a list of retrieved sources and check the finished draft against that list and the live pages before publishing.

### Does retrieval-augmented generation solve fabricated citations?

No. Retrieval reduces invented sources but does not remove misstatements. A preregistered Stanford evaluation published in 2024 found that retrieval-based legal research tools from LexisNexis and Thomson Reuters each hallucinated between 17% and 33% of the time. Check the finished draft whatever the pipeline.

### Can the check run without CiteGuild?

Yes. The script uses only the Python standard library and works with sources from any tool. CiteGuild is one optional retrieval source for articles from participating publishers; its JSON results can be appended to the same sources file.

### What should the agent do when no source supports a claim?

Narrow the claim to what a retrieved source does support, mark it for a person to research, or remove it. Do not attach a related page so that the sentence looks verified.
