---
title: "How to Find Internal Linking Opportunities With an AI Agent"
description: "Find the pages your own site forgets to link to, then have an AI agent propose links by reading. With a tested script, a rule to copy and trial results."
published_at: "2026-12-25"
updated_at: "2026-12-25"
author: "CiteGuild"
keywords: ["how to find internal linking opportunities", "internal linking AI", "internal link suggestions", "internal linking Claude skill", "find orphan pages"]
topics: ["internal links", "AI writing agents", "editorial workflows"]
related: [outbound-links-ai-writing, find-sources-ai-writing, original-research-methods-template]
howto_steps:
  - name: "List the pages with few links in text"
    text: "Run link_worklist.py on your sitemap with the --save option. It counts how many of your other pages link to each page in their text, and saves the text of every page."
  - name: "Search your own pages for the subject"
    text: "For each page near the top of the list, search the saved text for the question, command, error or product it covers, not only the words in its title."
  - name: "Read the section before proposing a link"
    text: "Open the section around each match. Propose a link only where a reader at that sentence would want the other page next."
  - name: "Give every page one outcome"
    text: "Record link, already linked well, no good place or merge. Merge pages that answer the same question instead of linking them."
  - name: "Approve, publish and run it again"
    text: "Have a person approve each row, publish the edits and run the script again to confirm the new links are on the live pages."
faqs:
  - question: "How do I find internal linking opportunities?"
    answer: "List the pages that few of your other pages link to in their text, starting with those that have none. For each one, search your own site for the question it answers, read the section around each match and add a link only where a reader would want that page next."
  - question: "How many internal links should a page have?"
    answer: "Google gives no number. It says there is no magical ideal number of links a page should contain, and that every page you care about should have a link from at least one other page on your site. Use zero links in text as the signal to look, not a target count."
  - question: "Do links in menus, footers and related-article boxes count?"
    answer: "They are links, and they help people and crawlers reach a page. They do not explain why a reader should open it. The script on this page counts them in a separate column, so a page that is linked only from a footer still appears on the list."
  - question: "Can an AI agent add internal links automatically?"
    answer: "It can propose them, but it needs to read the pages first, and a person should approve each edit. In our test, word matching alone picked sentences that a careful editor would mostly reject, so do not let a script or an agent insert links from matches without reading."
  - question: "What should I do when two pages cover the same topic?"
    answer: "If they answer the same question, choose the better page, move anything useful into it and redirect the other. A link between two near-copies sends the reader to the same answer twice. If they answer different questions, link them where one leads to the other."
---

*We ran the script on this page against ten blogs we operate on December 25, 2026, and tried earlier versions of the agent rule on two of them. Google and Ahrefs documentation was checked the same day.*

To find internal linking opportunities, start with the pages nobody links to. List the pages that your other pages rarely mention with a link, then look for places where a reader would want them. An AI agent is good at the second part, as long as it reads the pages instead of matching words.

We learned that by getting it wrong. Our first script also suggested where each link should go, by matching words from page titles. A second AI agent, asked to judge like a careful editor, approved 6 of its 26 suggestions. When an agent read the pages instead, it proposed links for 13 of 24 neglected pages. Those proposals have not been scored the same way, so treat them as a better starting point and not as a success rate.

This guide has the script that makes the list, the rule we gave the agent, and what happened when we used both.

On this page: [what counts as an opportunity](#what-counts), [make the list](#make-the-list), [why word matching fails](#word-matching), [the agent rule](#agent-rule), [our trial](#trial), [when to merge instead](#merge), [check the result](#check), and [questions](#questions).

<h2 id="what-counts">What counts as an opportunity</h2>

Google's [link guidance](https://developers.google.com/search/docs/crawling-indexing/links-crawlable#internal-links) sets a low bar: "Every page you care about should have a link from at least one other page on your site." It also asks you to link to the pages that help readers understand the one they are on, "in context", and says there is "no magical ideal number" of links.

That gives you two tests:

1. **The destination needs it.** Few or none of your other pages point to it in their text.
2. **The sentence needs it.** A reader who has just read that sentence would want the other page next.

Many tools cover one or the other. A crawl report tells you which pages lack links. A suggestion tool shows you sentences that mention a phrase. You need both, in that order, because the first test makes the job small enough to do properly.

A link in text is different from a link in a menu, a footer or a "related articles" box. Those boxes help people move around. They don't say why this page matters at this point in the argument.

<h2 id="make-the-list">Make the list</h2>

Save this as `link_worklist.py`. It needs Python 3.9 or later and nothing else. It reads every page in your sitemap, counts how many other pages link to each one in their text, and prints the pages with the fewest.

```python
#!/usr/bin/env python3
"""List the pages of a site that its other pages rarely link to in their text.

Usage: python3 link_worklist.py SITEMAP_URL [--only /blog/] [--max-links 1]
                                [--save NEW_FOLDER] [--json]
Reads the pages in the sitemap and does not change your site. Exit status 1 means
a page could not be read or none were found, so do not trust the counts.
"""

import argparse
import gzip
import hashlib
import http.client
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

AGENT = {"User-Agent": "link-worklist/1.0", "Accept-Encoding": "gzip"}
ERRORS = (OSError, ValueError, LookupError, EOFError, ET.ParseError, zlib.error,
          http.client.HTTPException)
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
TEXT = {"p", "li", "td", "dd", "blockquote", "figcaption"}
BREAKS = {"div", "section", "article", "main", "ul", "ol", "dl", "dt", "table", "tr", "th",
          "figure", "details", "summary", "hr", "body"}
OUTSIDE = {"nav", "header", "footer", "aside", "form", "pre"}
HIDDEN = {"script", "style", "button", "svg", "template", "noscript"}
NOINDEX = re.compile(r"(?:^|,)\s*(?:googlebot\s*:\s*)?(?:noindex|none)\s*(?:,|$)", re.I)


def fetch(url):
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("not an http address")
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as r:
        body = r.read()
        if body[:2] == b"\x1f\x8b":
            body = gzip.decompress(body)
        return body, r.headers, r.geturl()


def key(url):
    """Compare addresses without scheme, www, query, fragment or final slash."""
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.")
    return host + (urllib.parse.unquote(parts.path).rstrip("/") or "/")


def sitemap_urls(url, seen):
    if url in seen:
        return []
    seen.add(url)
    root = ET.fromstring(fetch(url)[0])
    if not root.tag.endswith(("urlset", "sitemapindex")):
        raise ValueError(f"{url} is not an XML sitemap")
    found = [e.text.strip() for e in root.findall("{*}url/{*}loc") if e.text]
    for child in root.findall("{*}sitemap/{*}loc"):
        found += sitemap_urls((child.text or "").strip(), seen)
    return found


class Page(HTMLParser):
    """Collect a page's text and links. A link counts as in text when its paragraph,
    list item or table cell has more than 25 characters outside its links."""

    def __init__(self, url):
        super().__init__()
        self.url, self.base, self.own, self.canonical = url, None, {key(url)}, ""
        self.title, self.h1, self.noindex, self.in_title = "", "", False, False
        self.lines, self.links, self.text_links = [], set(), set()
        self.skip, self.block, self.in_link = [], None, False
        self.text, self.found, self.link_chars = "", [], 0

    def address(self, href):
        try:
            return key(urllib.parse.urljoin(self.base or self.url, href.strip()))
        except ValueError:
            return ""

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        href, name = a.get("href", ""), a.get("name", "").lower()
        if tag == "base" and href and self.base is None:
            self.base = urllib.parse.urljoin(self.url, href)
        elif tag == "link" and href and "canonical" in a.get("rel", "").lower().split():
            self.canonical = self.address(href)
        elif tag == "meta" and name in ("robots", "googlebot"):
            self.noindex |= bool(NOINDEX.search(a.get("content", "")))
        elif tag == "a" and href:
            self.links.add(self.address(href))
            if not self.skip:
                self.found.append(self.address(href))
                self.in_link = True
        if tag in OUTSIDE or tag in HIDDEN:
            if tag in OUTSIDE and not self.skip:
                self.end_block()
            self.skip.append(tag)
        elif self.skip:
            return
        elif tag == "title":
            self.in_title = not self.title
        elif tag in TEXT or tag in HEADINGS or tag in BREAKS:
            self.end_block()
            self.block = None if tag in BREAKS else tag
        elif tag == "br":
            self.text += " "

    def handle_endtag(self, tag):
        if tag in self.skip:
            del self.skip[self.skip.index(tag):]
        elif self.skip:
            return
        elif tag == "a":
            self.in_link = False
        elif tag == "title":
            self.in_title = False
        elif tag in TEXT or tag in HEADINGS or tag in BREAKS:
            self.end_block()

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.text += data
            self.link_chars += len(data.strip()) if self.in_link else 0

    def end_block(self):
        text = " ".join(self.text.split())
        if self.block in HEADINGS and text:
            self.h1 = self.h1 or (text if self.block == "h1" else "")
            text = "#" * int(self.block[1]) + " " + text
        elif self.block in TEXT and len(text) - self.link_chars > 25:
            self.text_links.update(self.found)
        if text:
            self.lines.append(text)
        self.block, self.text, self.found, self.link_chars = None, "", [], 0


def read(url):
    if urllib.parse.urlsplit(url).query:
        raise ValueError("this script cannot tell pages apart by query string")
    body, headers, final = fetch(url)
    if "html" not in headers.get("Content-Type", ""):
        raise ValueError("not an HTML page")
    declared = re.search(rb"<meta[^>]*charset=[\"']?([\w-]+)", body[:2048], re.I)
    charset = headers.get_content_charset() or (declared and declared[1].decode()) or "utf-8"
    page = Page(final)
    page.own.add(key(url))
    page.noindex = any(NOINDEX.search(v) for v in headers.get_all("X-Robots-Tag") or [])
    page.feed(body.decode(charset, "replace"))
    page.close()
    page.end_block()
    if page.skip:
        raise ValueError(f"<{page.skip[0]}> is never closed, so the rest was not read")
    if sum(map(len, page.lines)) < 200:
        raise ValueError("almost no text in the HTML; it may need JavaScript")
    return page


def merge(pages):
    """Keep one entry per page, and drop canonical addresses that name another page."""
    unique = {}
    for page in pages:
        unique.setdefault(key(page.url), page).own.update(page.own)
    pages = list(unique.values())
    shared = Counter(p.canonical for p in pages)
    owned = {address for p in pages for address in p.own}
    for page in pages:
        if page.canonical and shared[page.canonical] == 1 and page.canonical not in owned:
            page.own.add(page.canonical)
    return pages


def worklist(pages, max_links=1):
    # A listing such as /blog/ sits above other pages. It links to all of them.
    listings = [p for p in pages
                if any(key(q.url).startswith(key(p.url).rstrip("/") + "/")
                       for q in pages if q is not p)]
    rows = []
    for target in pages:
        if target in listings:
            continue
        others = [p for p in pages if p is not target]
        in_text = [p.url for p in others if p.text_links & target.own and p not in listings]
        anywhere = sum(1 for p in others if p.links & target.own)
        if len(in_text) <= max_links:
            rows.append({"title": target.h1 or " ".join(target.title.split()), "url": target.url,
                         "linked_in_text_from": in_text, "linked_elsewhere": anywhere - len(in_text)})
    rows.sort(key=lambda r: (len(r["linked_in_text_from"]), r["linked_elsewhere"]))
    return rows, [p.url for p in listings]


def save(pages, folder):
    """Write each page's text and links to a file, so an agent can search them."""
    folder.mkdir(parents=True, exist_ok=True)
    for page in pages:
        address = key(page.url)
        name = re.sub(r"[^a-z0-9]+", "-", address.lower()).strip("-")[:120]
        name += "-" + hashlib.sha256(address.encode()).hexdigest()[:8]
        lines = [page.url, " ".join(page.title.split()), "", *page.lines, "", "Links in text:",
                 *sorted(page.text_links), "", "Other links:", *sorted(page.links - page.text_links)]
        (folder / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("sitemap")
    parser.add_argument("--only", default="", help="read only addresses whose path contains this")
    parser.add_argument("--max-links", type=int, default=1, help="list pages with at most this many")
    parser.add_argument("--save", type=Path, metavar="NEW_FOLDER", help="write each page's text here")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.save and args.save.exists() and (not args.save.is_dir() or any(args.save.iterdir())):
        sys.exit(f"{args.save} already exists; choose a new folder")
    try:
        urls = [u for u in dict.fromkeys(sitemap_urls(args.sitemap, set()))
                if args.only in urllib.parse.urlsplit(u).path]
    except ERRORS as error:
        sys.exit(f"could not read the sitemap: {error!r}")
    pages, unread, noindex = [], [], []
    for url in urls:
        try:
            page = read(url)
            noindex.append(url) if page.noindex else pages.append(page)
        except ERRORS as error:
            unread.append({"url": url, "reason": str(error) or repr(error)})
        time.sleep(0.2)
    pages = merge(pages)
    rows, listings = worklist(pages, args.max_links)
    if args.save:
        save(pages, args.save)
    if args.json:
        print(json.dumps({"pages_read": len(pages), "unread": unread, "noindex": noindex,
                          "listings": listings, "pages": rows}, indent=2))
    else:
        print(f"{len(pages)} pages read, {len(unread)} not read, {len(noindex)} noindex left out")
        for item in unread:
            print(f"NOT READ  {item['url']}  {item['reason']}")
        for url in listings:
            print(f"LISTING, not checked  {url}")
        print("in text  elsewhere  page")
        for row in rows:
            print(f"{len(row['linked_in_text_from']):>7}  {row['linked_elsewhere']:>9}  {row['url']}")
    return 1 if unread or not pages else 0


if __name__ == "__main__":
    sys.exit(main())
```

Run it on your blog and save the text of each page for the next step:

```bash
python3 link_worklist.py https://example.com/sitemap.xml --only /blog/ --save link-text
```

Choose a new folder that your site does not publish, and keep it out of Git. The script refuses a folder that already has files in it, so an agent never searches old copies.

This is part of the output for the ShipRust blog, another product we run:

```text
23 pages read, 0 not read, 0 noindex left out
in text  elsewhere  page
      0          0  https://shiprust.com/blog/axum-sse-streaming
      0          0  https://shiprust.com/blog/axum-mcp-server
      0         22  https://shiprust.com/blog/the-numbers-behind-shiprust
      1          0  https://shiprust.com/blog/axum-cron-jobs
```

**In text** is the number of other pages that link to it from a paragraph, list item or table cell with more than 25 characters outside its links. **Elsewhere** is the number of other pages that link to it only from somewhere else: a menu, a footer, a sidebar, a related box or a bare list of links. The third row shows why the columns are separate: every other post links to that page from the footer, and none does so from its text.

Before you act on the list, check these things:

- **Pages it could not read.** They are printed as `NOT READ`, and the exit status is `1`. A page that was not read may contain links you are counting as missing.
- **Pages outside the filter.** With `--only /blog/`, links from your home page and product pages are not counted. Remove the option to read the whole sitemap.
- **Pages missing from the sitemap.** The script cannot see them. If your [sitemap skips published articles](/for/saas-link-building#missing-from-sitemap), fix that first.
- **Links added by JavaScript.** The script reads the HTML your server sends and does not run scripts.
- **Listing pages.** A page that sits above others, such as `/blog/`, is printed as `LISTING` and not checked. Its links count as elsewhere, because an index links to everything.
- **Unusual layouts.** A dated list of recent posts can look like text. A callout in an `<aside>` or a paragraph typed straight into a `<div>` counts as elsewhere. Open a few pages and compare before you trust the counts.

It also compares addresses as written. A link to an old address that redirects is not matched to the new page. Point those links at the current address.

### What we found on our own blogs

On the nine blogs we are actively working on, the script read 194 posts and four index pages:

| Result | Posts |
| --- | --- |
| At most one other post links to it in text | 74 |
| No other post links to it in text | 32 |
| No other post links to it anywhere, menus included | 17 |

Those are our own sites, built with similar habits, so don't read the numbers as typical. Six of the 17 are on the ShipRust blog above.

<h2 id="word-matching">Why word matching picks bad places</h2>

The obvious next step is to search for each page's topic and link the matches. We built that. For every neglected page, the script looked for sentences on other pages that shared a two-word phrase from its title and enough of the title's less common words. It printed up to three per page.

On those nine blogs it found something for 18 pages on five of them, 26 sentences in all. We gave the pairs to a separate AI agent, which had not seen our own view, and asked it to open both pages and approve only the links a careful editor would add. It approved 6.

The rejected ones fall into patterns you will meet in any tool that works this way:

- **Same words, different subject.** A sentence about `TRUNCATE ... CASCADE` was matched to a guide about foreign key cascades. The guide itself says those are different things.
- **A passing mention.** "Partial indexes" appeared in a list of reasons that clean test data misleads. That reader is choosing test data, not testing an index.
- **Text that isn't prose.** Two of the highest scores were sample titles in a table of examples.
- **Already answered.** Several sentences already linked to a better page.

The matcher also missed good places. A short FAQ answer about testing an extension upgrade had no link to our full guide on that exact subject, and the script did not print it.

Commercial tools can use better signals than page titles. Ahrefs, for example, [looks for mentions](https://ahrefs.com/academy/how-to-use-ahrefs/site-audit/link-opportunities) of the top ten keywords that already bring each page traffic. That is a stronger clue for established pages. Our guess is that it has less to go on for a new page that gets no search traffic yet, which is often the page that needs links. Either way, a match tells you that two pages share words. Someone still has to read them.

So we took the matching out. The script above makes the list, and the agent does the reading.

<h2 id="agent-rule">Give the agent a rule for reading</h2>

Put this in `AGENTS.md`, `CLAUDE.md` or your prompt. It works with any agent that can run a command and read files:

```markdown
## Internal links

- Run: python3 link_worklist.py SITEMAP_URL --only /blog/ --save link-text
  Start with the pages that have the fewest links in text. If any page was
  not read, say so before anything else.
- For each one, read its file in link-text/. Then search the other files for the
  question, command, error or product it covers, and for the problem a reader
  has just before they need it. Do not search only for words from its title.
- Read the section around a match before you propose it. Propose a link only
  where a reader at that sentence would want the other page next. "Both pages
  are about the same subject" is not a reason.
- Give each page one outcome: link, already linked well, no good place, merge.
  Use merge when two pages answer the same question. Do not link them.
- Propose at most two links per page. Skip a sentence that already links to
  something on the same subject.
- Use words that are already in the sentence as the link text. They should
  tell the reader what they will get. Do not write a sentence just to hold a
  link. Adding an item to an existing list of links is fine.
- Never link from a heading, a quote, a caption, a table of examples, sample
  output or a code block. The saved text loses that formatting, so check the live page.
- Return a table: outcome, page to edit, exact sentence, link text,
  destination, and what the reader gets. Change nothing until a person
  approves the rows.
```

"No good place" matters most. An agent that must return a link for every page will find one for every page. Give it a respectable way to say no.

For links that leave your site, use the separate [outbound link policy](/blog/outbound-links-ai-writing#agent-policy). An external link supports a claim. An internal link offers a next step.

<h2 id="trial">What happened when we tried it</h2>

We gave the worklists for two of our blogs to an AI agent, 12 neglected pages each. For both runs the list still included the matched sentences, so the agent could use them or look for its own. For the second run we also gave it the saved page text and a revised rule.

| | PGSandbox blog | ShipRust blog |
| --- | --- | --- |
| Neglected pages | 12 | 12 |
| Pages with at least one good place | 6 | 7 |
| Links proposed | 8 | 10 |
| Proposed links that used a matched sentence | 2 | 0 |

Of the 18 links it proposed, 16 came from reading. For the other 11 pages it proposed nothing. Some were already linked in the one place that made sense. For others, no sentence on the blog led there.

Three of its proposals show what matching cannot see:

- A guide to database extensions says "run `ALTER EXTENSION name UPDATE`" in a one-line FAQ answer. The site has a complete walkthrough of that step.
- A guide to generated columns tells the reader to build one database template per PostgreSQL version. Another guide shows how.
- A post about charging for AI features explains that the model runs in a background task so an answer survives a dropped connection. The streaming guide builds exactly that, and no other post linked to it.

The agent also told us where the rule was vague, and we changed it. It had no outcome for "already linked well", no limit on links per page and no warning about sample text. The version above includes those fixes. We have not run a third trial on the final wording.

These were proposals, checked against the live pages for exact wording. We have not measured whether the links change rankings or traffic, and this trial cannot tell you that.

<h2 id="merge">When the answer is to merge, not link</h2>

The tenth blog was different, so we left it out of the numbers above. It is an older one with 76 posts, and 51 of them had no link in text from any other post. The matcher found 83 candidate sentences there, because many of the posts answer the same question in slightly different words.

Linking those posts to each other would send a reader from one version of an answer to another. If your list looks like this, stop adding links. Pick the best page for each question, move anything useful into it and redirect the rest. Check first which version has the visitors and the links from other sites. Then run the script again.

<h2 id="check">Check the result</h2>

After you publish the edits, run the same command again with a new folder. The page should have moved down or left the list. If it hasn't, look for one of these:

- The link points to an old address that redirects.
- The page with the link is not in the sitemap, or is outside your `--only` filter.
- Your site adds the link with JavaScript.
- The link sits in a very short sentence or outside a paragraph, so it counts as elsewhere.
- A cache is still serving the old page.

Then make it a habit. When you publish a new article, it starts with no links from older ones. Run the list once after each launch, while you still remember which older pages led you to write it.

<h2 id="where-citeguild-fits">Where CiteGuild fits</h2>

CiteGuild is a free source network for writing agents. Members submit a sitemap, and it indexes their articles. Since December 24, 2026, it also compares those articles and lists links that are not there yet, in two groups: related pages on your own site, and related articles on other members' sites. You approve or dismiss each one in the dashboard, and your agent can do the same through MCP with `list_link_suggestions` and `decide_link_suggestion`.

Treat those suggestions like any other match. A suggestion means the two pages cover the same subject. It does not mean the link belongs in that sentence, so read both pages first. CiteGuild never edits your site, never suggests link text, and no member owes another a link. New members join through the [waitlist](/waitlist).

<h2 id="questions">Questions</h2>

### How do I find internal linking opportunities?

List the pages that few of your other pages link to in their text, starting with those that have none. For each one, search your own site for the question it answers, read the section around each match and add a link only where a reader would want that page next.

### How many internal links should a page have?

Google gives no number. It says there is no magical ideal number of links a page should contain, and that every page you care about should have a link from at least one other page on your site. Use zero links in text as the signal to look, not a target count.

### Do links in menus, footers and related-article boxes count?

They are links, and they help people and crawlers reach a page. They do not explain why a reader should open it. The script on this page counts them in a separate column, so a page that is linked only from a footer still appears on the list.

### Can an AI agent add internal links automatically?

It can propose them, but it needs to read the pages first, and a person should approve each edit. In our test, word matching alone picked sentences that a careful editor would mostly reject, so do not let a script or an agent insert links from matches without reading.

### What should I do when two pages cover the same topic?

If they answer the same question, choose the better page, move anything useful into it and redirect the other. A link between two near-copies sends the reader to the same answer twice. If they answer different questions, link them where one leads to the other.
