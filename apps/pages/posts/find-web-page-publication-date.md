---
title: "How to Find the Publication Date of a Web Page"
description: "Find when a web page was published or updated, know which date to trust, and run a tested script that checks it against the Wayback Machine."
published_at: "2026-12-22"
updated_at: "2026-12-27"
author: "CiteGuild"
keywords: ["how to find publication date of website", "when was a web page published", "when was a web page last updated", "check source date"]
topics: ["source selection", "citation verification", "AI writing agents"]
related: [stop-ai-inventing-citations, archive-cited-sources, find-sources-ai-writing]
howto_steps:
  - name: "Read the date on the page"
    text: "Look near the headline and at the end of the article. Note whether the label says published or updated."
  - name: "Look for labelled dates in the source"
    text: "View the page source and search for datePublished, dateModified, article:published_time and article:modified_time."
  - name: "Treat unlabelled dates as clues"
    text: "A date in the URL, a time element, a sitemap lastmod value or a Last-Modified header can point to a date, but none of them says when the article was published."
  - name: "Compare with the first archived copy"
    text: "Look up the first Wayback Machine capture of the URL. The URL was in use by that day, so a later published date needs an explanation."
  - name: "Record the date with its label, or record that there is none"
    text: "Save the published date, the updated date and the day you read the page as three separate values. If the page gives no published date, write undated instead of guessing."
faqs:
  - question: "How do I find the publication date of a web page that shows no date?"
    answer: "View the page source and search for datePublished and article:published_time. If neither is there, look up the first Wayback Machine capture of the URL. That gives you a day the URL was already in use, not the day the page was published. If nothing states a published date, cite the page as undated and record the day you read it."
  - question: "How can I tell when a web page was last updated?"
    answer: "Look for an Updated or Last updated line on the page, then for dateModified or article:modified_time in the source. The Last-Modified response header is weaker evidence: on many sites it changes whenever the page is rebuilt or served, even if the text did not change."
  - question: "Is the first Wayback Machine capture the publication date?"
    answer: "No. It is the first time the archive saved that URL. The page may have been online for years before that, and the URL may have held a different page or belonged to a different owner. Use the capture to test a stated date, not to replace it."
  - question: "Which date should I use when I cite a web page?"
    answer: "Use the published date to say when something was announced or argued. Use the updated date to say how recent a maintained page is. For documentation and pricing pages, also give the day you read the page, because the text can change without notice."
  - question: "Can an AI agent work out a page's date on its own?"
    answer: "It can read dates that the page labels. It should not choose one from the body text, because example code, copyright lines and related-article lists also contain dates. Tell the agent to record undated when no labelled date exists."
---

*We tested the script on this page on December 22, 2026, against 64 live pages. Documentation was checked the same day.*

To find the publication date of a web page, read the date next to the headline, then view the page source and search for `datePublished` or `article:published_time`. If you find a date, compare it with the first copy of the page in the Wayback Machine. If you find none, record the page as undated.

That last step is the one people and agents skip. When we checked the pages our own guides cite, 49 of the 62 we could read had no publication date labelled in their markup. A date-extraction library still returned a date for 47 of those 49. Some of its answers came from example code.

This guide covers where dates live, which ones to trust, a script that checks them, and a rule that stops a writing agent from guessing.

On this page: [the quick check](#quick-check), [which date you need](#which-date), [where dates live](#where-dates-live), [what we found](#what-we-found), [the archive test](#archive-test), [the script](#script), [the agent rule](#agent-rule), [dates on your own pages](#your-pages), and [questions](#questions).

<h2 id="quick-check">Find a page's date by hand</h2>

1. **Read the page.** Look near the headline and at the end of the article. Note the label: "Published" and "Updated" answer different questions.
2. **Search the source.** Open View Source and search for `datePublished`, `dateModified`, `article:published_time` and `article:modified_time`.
3. **Collect the clues.** Check the URL for a date, and the site's XML sitemap for a `lastmod` value. These are hints, not answers.
4. **Look up the first archived copy.** Enter the URL at [web.archive.org](https://web.archive.org/) and open the earliest capture. The URL was in use by that day.
5. **Write down what you found, with its label.** Keep the published date, the updated date and the day you read the page apart. If nobody states a published date, write "undated".

Search results may show a date too. Treat it as another clue. Google calls it a byline date, describes it as [an estimate](https://developers.google.com/search/docs/appearance/publication-dates) of when the page was published or updated, and says it does not depend on a single date factor "because all factors can be prone to issues."

<h2 id="which-date">Decide which date your sentence needs</h2>

A web page can have three useful dates. They are not interchangeable.

| Your sentence says | Date to use | Why |
| --- | --- | --- |
| Someone announced, reported or argued something | Published | It places the statement in time |
| A maintained page currently recommends something | Updated, plus the day you read it | The text may have changed since it first appeared |
| A product costs or does something today | The day you read it | Pricing pages and documentation can change without a new date |
| A study found something | The study's own publication date | A blog post about the study has a later date than the evidence |

The updated date is also the easiest to over-read. It tells you that something on the page changed, not that anyone rechecked your claim. Staleaway's guide to [finding outdated content](https://staleaway.com/blog/find-outdated-website-content) makes the same point from the site owner's side: an old date does not prove a page is wrong, and a recent date does not prove it is right.

<h2 id="where-dates-live">Where dates live, and how far to trust each one</h2>

| Signal | What it states | How it goes wrong |
| --- | --- | --- |
| Visible "Published" or "Updated" line | What the publisher tells readers | It can be missing, or show only the latest update |
| `datePublished` and `dateModified` in JSON-LD | [First publication](https://schema.org/datePublished) and latest change, labelled | A redesign or import can reset them; other items on the page can carry their own |
| [`article:published_time`](https://ogp.me/#type_article) meta tag | When the article was first published, labelled | Same reset problem |
| `citation_publication_date` or `citation_date` | Publication date on scholarly pages | `citation_online_date` is a different thing: Google Scholar defines it as [the date of entry into the repository](https://scholar.google.com/intl/en/scholar/inclusion.html) |
| `<time>` element | A date, with no meaning attached | It may belong to a comment or a related article |
| Date in the URL | Often the publish date on blogs | It can be a version number |
| Sitemap `lastmod` | Last significant change, [if the site keeps it accurate](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap) | Some platforms stamp every page on each site rebuild |
| `Last-Modified` header | When the server believes [the response it sent](https://www.rfc-editor.org/rfc/rfc9110.html#name-last-modified) last changed | It can move without any change to the text |

Trust the labelled signals first, and only when they agree with each other. Use the rest to decide what to look at next.

<h2 id="what-we-found">What we found on 64 pages</h2>

We took every external page linked from the 11 guides on this blog on December 22, 2026, left out links to our own code repositories, and ran the script below on the remaining 64. Two press-release sites refused the request, which left 62 pages.

| Result | Pages |
| --- | --- |
| A labelled published date | 13 |
| Only a labelled updated date | 9 |
| Neither | 40 |

Of the 13 pages with a published date, 8 agreed with an archived copy and one had no copy to compare. Three had a published date later than an archived copy of the same URL, although for two of those, both home pages, the old copy was an unrelated earlier use of the domain. One page carried several published dates.

Our guides cite mostly documentation, help centers and vendor pages, so do not read these numbers as a rate for news sites or blogs. They do describe the kind of page a technical writing agent cites. "No labelled date" also means none in the markup: a page can still show a "Last updated" line that only a reader would notice.

### An extractor can return a date the page never gave

We ran [htmldate](https://htmldate.readthedocs.io/en/latest/) 1.11.0, a well-documented Python library for this job, on the same pages and asked for the original publication date. On pages with a labelled date it did well: it matched one of the page's published dates on 11 of 13.

The other 49 pages are the problem. It returned a date for 47 of them. For 43 of those we also had an archived copy, and 25 of the 43 dates were more than a day later than that copy. Unless the earlier copy was a different page, those dates are not its first publication.

Some answers were right. The library read June 30, 2018 correctly from the URL of a Brendan Gregg blog post, and others matched a visible "last updated" line. But some were not about the page at all:

- **The curl manual** came back as September 1, 2021. That date is in a sample command that shows how `-z` works.
- **Google's Benchmark user guide** came back as June 25, 2016, the timestamp in a block of sample output.
- **Exa's search API reference** came back as November 7, 2023, a placeholder value in a sample request.

We confirmed all three by removing the example text and running the library again. Each time the answer changed.

This is documented behavior. The [options page](https://htmldate.readthedocs.io/en/latest/options.html) says the default mode falls back to a guess based on the whole document, and that the fast mode returns fewer dates that are more often correct. In fast mode the library returned 29 dates for the 49 pages, including the Benchmark and Exa ones. htmldate is a good fit for dating a large set of articles. For one citation, you need to know which label the date came from, and a bare date does not tell you.

### Labelled dates need a second look too

- **Two dates on one paper.** The arXiv page for [a 2023 paper on generative search engines](https://arxiv.org/abs/2304.09848) carries April 19, 2023 as `citation_date` and October 23, 2023 as `citation_online_date`. The first is the submission. The second is the revised version. Our first draft of the script read both as published and reported a conflict that was not there.
- **Other articles' dates.** A [Stack Overflow blog post](https://stackoverflow.blog/2026/12/03/making-an-ai-agent-cite-a-source-for-every-claim/) from December 3 also marks up the dates of the newer posts it links to. A parser that takes the latest `datePublished` picks the wrong article.
- **A version that looks like a date.** The Model Context Protocol documentation has `2026-07-28` [in its URLs](https://modelcontextprotocol.io/docs/2026-07-28/develop/connect-remote-servers). That is the version of the specification.
- **A header that is always fresh.** 22 of the 62 pages sent a `Last-Modified` header. On 14 of them it was within a day of our request.

<h2 id="archive-test">Test the stated date against the first archived copy</h2>

A page cannot have been first published after someone archived it. That makes the first Wayback Machine capture a useful test: if the published date is later than the capture, the date on the page is not the whole story.

The reporter page on [Source of Sources](https://www.sourceofsources.com/reporter/) shows how this works. Its markup gives September 30, 2025 as the published date. The Wayback Machine has [a copy from May 30, 2024](https://web.archive.org/web/20240530103708/https://www.sourceofsources.com/reporter/) with the same heading and query form, and that copy's own markup says April 13, 2024. The page is at least 16 months older than its current published date. Nothing here suggests bad intent; moving or rebuilding a site can reset dates.

The test works in one direction only:

- **A later capture proves nothing.** The archive may have found the page years after it went live, or the site may have moved it to a new URL.
- **No capture proves nothing.** The Internet Archive says some sites are missing because [its crawlers did not know about them](https://help.archive.org/help/using-the-wayback-machine/), or because access was blocked.
- **An earlier capture can be a different page.** A URL can change purpose or owner. In our sample, a 2008 capture of a company's home page showed an unrelated site. Open the capture before you draw a conclusion.

The archive also protects the citation itself. Our guide to [archiving the sources you cite](/blog/archive-cited-sources) checks that a copy contains your passage.

<h2 id="script">Check a page's dates with a script</h2>

Save this as `page_dates.py`. It needs Python 3 and nothing else. It lists the dates it finds in the markup, URL and response header, each with its source. Then it asks the Wayback Machine for the first successful capture and prints a verdict.

```python
#!/usr/bin/env python3
"""List the dates a web page gives for itself, then test the published date
against the first copy in the Wayback Machine.

Usage: python3 page_dates.py [--no-archive] [--json] URL [URL ...]
Exit status 0 means every page is CONSISTENT: one published date, and an archived
copy that does not contradict it. A page with no archived copy exits with 1.
"""

import gzip
import http.client
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser

AGENT = {"User-Agent": "page-dates/1.0", "Accept-Encoding": "gzip"}
META = {
    "article:published_time": "published", "article:modified_time": "modified",
    "og:updated_time": "modified", "datepublished": "published",
    "datemodified": "modified", "citation_publication_date": "published",
    "citation_date": "published", "citation_online_date": "clue",
    "dc.date.issued": "published",
    "dcterms.issued": "published", "dcterms.created": "published",
    "dcterms.modified": "modified", "parsely-pub-date": "published",
    "last-modified": "modified", "date": "clue", "dc.date": "clue",
}
PAGE_TYPE = re.compile(r"(Article|Posting|WebPage|Report|FAQPage)$")
ERRORS = (OSError, ValueError, LookupError, EOFError, http.client.HTTPException)
URL_DATE = re.compile(r"/((?:19|20)\d\d)[/-](\d\d)[/-](\d\d)(?=\D|$)")


def to_day(value):
    """Return the calendar day as the page wrote it, ignoring time zones."""
    text = str(value or "").strip()
    match = (re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", text)
             or re.match(r"(\d{4})(\d\d)(\d\d)(?!\d)", text))
    try:
        if match:
            return date(*map(int, match.groups()))
        for pattern in ("%B %d, %Y", "%b %d, %Y", "%d %B %Y", "%d %b %Y"):
            try:
                return datetime.strptime(text, pattern).date()
            except ValueError:
                pass
        return parsedate_to_datetime(text).date()
    except (TypeError, ValueError):
        return None


class PageDates(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found, self.json_ld, self.times = [], None, 0

    def add(self, kind, source, value):
        day = to_day(value)
        if day:
            self.found.append((kind, source, day))

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "script" and "ld+json" in a.get("type", ""):
            self.json_ld = ""
        prop = a.get("itemprop", "").lower()
        value = a.get("content") or a.get("datetime")
        if prop in ("datepublished", "datemodified"):
            self.add(META[prop], f"itemprop {a['itemprop']}", value)
        elif tag == "meta":
            name = (a.get("property") or a.get("name") or a.get("http-equiv") or "").lower()
            if name in META:
                self.add(META[name], f"meta {name}", value)
        elif tag == "time" and value and self.times < 3:
            self.times += 1
            self.add("clue", "time element", value)

    def handle_data(self, data):
        if self.json_ld is not None:
            self.json_ld += data

    def handle_endtag(self, tag):
        if tag == "script" and self.json_ld is not None:
            try:
                self.walk(json.loads(self.json_ld, strict=False))
            except ValueError:
                pass
            self.json_ld = None

    def walk(self, node):
        if isinstance(node, list):
            for item in node:
                self.walk(item)
        elif isinstance(node, dict):
            types = node.get("@type") or ""
            for name in types if isinstance(types, list) else [types]:
                if PAGE_TYPE.search(str(name)):
                    self.add("published", f"JSON-LD {name}", node.get("datePublished"))
                    self.add("modified", f"JSON-LD {name}", node.get("dateModified"))
            for value in node.values():
                self.walk(value)


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as r:
        body = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
        return body.decode(r.headers.get_content_charset() or "utf-8", "replace"), r.headers


def first_archived(url):
    query = urllib.parse.urlencode(
        {"url": url, "limit": 1, "fl": "timestamp", "filter": "statuscode:200"})
    stamp = get(f"https://web.archive.org/cdx/search/cdx?{query}")[0].strip()
    return datetime.strptime(stamp[:8], "%Y%m%d").date() if stamp else None


def inspect(url, archive=True):
    url = url.split("#", 1)[0]
    html, headers = get(url)
    if "html" not in headers.get("Content-Type", ""):
        raise ValueError("not an HTML page; open it yourself")
    page = PageDates()
    page.feed(html)
    in_url = URL_DATE.search(urllib.parse.urlsplit(url).path)
    if in_url:
        page.add("clue", "URL path", "-".join(in_url.groups()))
    page.add("server", "Last-Modified header", headers.get("Last-Modified"))
    seen, note = None, "archive lookup skipped"
    if archive:
        try:
            seen = first_archived(url)
            note = "" if seen else "no archived copy"
        except ERRORS as error:
            note = f"archive lookup failed: {error!r}"
    published = sorted({d for kind, _, d in page.found if kind == "published"})
    modified = sorted({d for kind, _, d in page.found if kind == "modified"})
    if not published:
        verdict = "NO PUBLISHED DATE"
    elif (published[-1] - published[0]).days > 1 or (published[0] - date.today()).days > 1:
        verdict = "CONFLICT"
    elif seen and (published[0] - seen).days > 1:
        verdict = "OLDER THAN STATED"
    elif modified and (published[0] - modified[-1]).days > 1:
        verdict = "CONFLICT"
    elif not seen:
        verdict = "NOT CROSS-CHECKED"
    else:
        verdict = "CONSISTENT"
    return {"url": url, "verdict": verdict, "note": note,
            "published": published, "modified": modified, "first_archived": seen,
            "signals": list(dict.fromkeys(page.found))}


def main(args):
    urls = [a for a in args if not a.startswith("--")]
    if not urls or set(args) - set(urls) - {"--no-archive", "--json"}:
        sys.exit(__doc__)
    results, clean = [], True
    for url in urls:
        try:
            row = inspect(url, "--no-archive" not in args)
        except ERRORS as error:
            row = {"url": url, "verdict": "UNREAD", "note": repr(error), "signals": []}
        clean &= row["verdict"] == "CONSISTENT"
        results.append(row)
        if "--json" in args:
            continue
        print(f"{row['verdict']}  {row['url']}")
        for kind, source, day in row["signals"]:
            print(f"  {day}  {kind:<10}  {source}")
        if row.get("first_archived"):
            print(f"  {row['first_archived']}  existed by  first Wayback Machine copy")
        if row["note"]:
            print(f"  note: {row['note']}")
    if "--json" in args:
        print(json.dumps(results, indent=2, default=str))
    return 0 if clean else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

Run it on one page or several:

```bash
python3 page_dates.py https://www.sourceofsources.com/reporter/
```

This was the output on December 22, 2026, shortened to one line per kind of date:

```text
OLDER THAN STATED  https://www.sourceofsources.com/reporter/
  2026-01-16  modified    JSON-LD Article
  2025-09-30  published   JSON-LD Article
  2024-05-30  existed by  first Wayback Machine copy
```

| Verdict | What it means | What to do |
| --- | --- | --- |
| `CONSISTENT` | One labelled published date, and the first archived copy does not contradict it | Use it, with its label |
| `NO PUBLISHED DATE` | Nothing in the markup is labelled as a published date | Read the page for a visible date; otherwise record "undated" |
| `CONFLICT` | Several published dates, or one that is in the future or after the updated date | Open the page and find which date belongs to the article |
| `OLDER THAN STATED` | An archived copy is older than the published date | Open the capture and compare it with the live page |
| `NOT CROSS-CHECKED` | One labelled published date, but no archived copy to test it against, or the lookup failed or was skipped | Use the date as the page's own claim; run the check again if the lookup failed |
| `UNREAD` | The page refused the request, did not load, or is not HTML | Open it yourself |

The script exits with status `0` only when every page is `CONSISTENT`. New pages often have no archived copy yet, so expect `NOT CROSS-CHECKED` and exit status `1` for them. That is deliberate: a check that could not run is not a pass. Add `--json` to feed the result to an agent, or `--no-archive` to skip the lookup. Dates within a day of each other count as the same, because time zones can shift them.

It has limits. It does not run JavaScript, read PDFs or interpret visible text such as "Updated last spring". Markup for related articles can trigger a `CONFLICT` that a quick look resolves. It also cannot tell whether an update touched the sentence you plan to cite.

<h2 id="agent-rule">Give your writing agent a date rule</h2>

An agent asked for a date tends to supply one. Tell it that "undated" is an acceptable answer. Put this in `AGENTS.md`, `CLAUDE.md` or your system prompt:

```markdown
## Source dates

- For every source, record three values: published, updated and read.
  Copy each date from the page and note where it was labelled.
- Never take a date from body text, sample code, a copyright line, the URL
  or a Last-Modified header and call it the published date.
- If the page gives no labelled or visible published date, record "undated".
  Do not estimate one.
- Run: python3 page_dates.py URL
  For any verdict other than CONSISTENT, open the page before using a date.
- In the draft, write "published", "updated" or "as of" so readers know
  which date they are looking at.
```

If your agent already keeps an evidence file, add the three dates to each row. The [pre-publish citation check](/blog/stop-ai-inventing-citations#evidence-rows) ignores extra fields, so the two scripts work side by side. It will also catch a year in your claim that the quoted passage does not contain.

In the article itself, plain wording is enough: "Exa's search reference (undated, read December 22, 2026)" tells the reader exactly what you know.

<h2 id="your-pages">Make the dates on your own pages easy to read</h2>

If you publish work you want others to cite, the same checks apply to you. First make sure AI search tools [are allowed to read the page](/blog/robots-txt-ai-crawlers). Then:

- **Show the date and label it.** Google's guidance suggests text such as "Published" or "Last updated" in a prominent place.
- **Repeat it in structured data.** Use `datePublished` and `dateModified`, and make them match the visible date.
- **Keep the original published date.** When you revise a page, change the updated date and say what changed. When you move to a new platform, check that the import kept the old dates.
- **Do not refresh the date without a real change.** For the sitemap `lastmod` value, Google counts an update to the main content as significant and a new copyright year as not.

For studies and surveys, the collection date matters as much as the publication date. The [original research methods template](/blog/original-research-methods-template) has a place for both.

<h2 id="where-citeguild-fits">Where CiteGuild fits</h2>

CiteGuild helps a writing agent find articles from participating publishers. Each result includes `last_seen_at`, the time CiteGuild last observed the article. It is not a publication date, so do not cite it as one. Open the result and check its dates like any other source, then [decide whether it supports your claim](/blog/find-sources-ai-writing#check-support).

<h2 id="questions">Questions</h2>

### How do I find the publication date of a web page that shows no date?

View the page source and search for `datePublished` and `article:published_time`. If neither is there, look up the first Wayback Machine capture of the URL. That gives you a day the URL was already in use, not the day the page was published. If nothing states a published date, cite the page as undated and record the day you read it.

### How can I tell when a web page was last updated?

Look for an Updated or Last updated line on the page, then for `dateModified` or `article:modified_time` in the source. The `Last-Modified` response header is weaker evidence: on many sites it changes whenever the page is rebuilt or served, even if the text did not change.

### Is the first Wayback Machine capture the publication date?

No. It is the first time the archive saved that URL. The page may have been online for years before that, and the URL may have held a different page or belonged to a different owner. Use the capture to test a stated date, not to replace it.

### Which date should I use when I cite a web page?

Use the published date to say when something was announced or argued. Use the updated date to say how recent a maintained page is. For documentation and pricing pages, also give the day you read the page, because the text can change without notice.

### Can an AI agent work out a page's date on its own?

It can read dates that the page labels. It should not choose one from the body text, because example code, copyright lines and related-article lists also contain dates. Tell the agent to record undated when no labelled date exists.
