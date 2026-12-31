---
title: "Gemini grounding-api-redirect Links: What They Are and How to Replace Them"
description: "vertexaisearch.cloud.google.com links in Gemini answers are temporary. See how long they last, why you can't decode them, and how to get the real page."
published_at: "2026-12-31"
author: "CiteGuild"
keywords: ["grounding-api-redirect", "vertexaisearch.cloud.google.com", "vertexaisearch cloud google com grounding api redirect", "gemini source links expired", "gemini grounding redirect url"]
topics: ["citation verification", "AI writing agents", "outbound links"]
related: [ai-citation-markers, archive-cited-sources, stop-ai-inventing-citations]
howto_steps:
  - name: "List every temporary link"
    text: "Run grounding_links.py on the draft. It prints each link with its line numbers, the publisher if the text names one, and the sentence in front of it. It opens nothing."
  - name: "Open each link yourself, soon"
    text: "Click the link in a browser while it still works. It forwards you to the page Gemini used."
  - name: "Check the page, then copy its address"
    text: "Find the passage that supports your sentence. Copy the address from the browser and put it in place of the Google link."
  - name: "Search the publisher's site if the link is dead"
    text: "Search for site: followed by the publisher's domain and the main words of the sentence. If no page supports it, find another source or cut the sentence."
  - name: "Check again before you publish"
    text: "Run the script once more. It exits with status 0 when it finds no temporary link."
faqs:
  - question: "What is vertexaisearch.cloud.google.com?"
    answer: "It is a Google Cloud address. When it is followed by /grounding-api-redirect/ and a long code, it is a source link from a Gemini answer that used Google Search. Opening it forwards you to the publisher's page."
  - question: "Is a grounding-api-redirect link safe to open?"
    answer: "The link itself belongs to Google, but it leads to another website, and you cannot see which one from the address. Check the address bar after it opens, as you would with any short link."
  - question: "How long do grounding-api-redirect links work?"
    answer: "Up to 30 days, according to the one Google page we found that gives a number. That page describes an API that Google has since deprecated, and the current Gemini guides we read give no lifetime. Replace the link the day you get it."
  - question: "Can I decode the link to find the original URL?"
    answer: "Not as far as we could tell. We decoded the codes from 7,103 public links as base64, and none contained a readable web address."
  - question: "Can I resolve the links with a script?"
    answer: "It works technically, and many projects do it. But Google's page says the links must be opened by the end user and must not be queried by automated means, and that Google might stop providing them if it detects automated access. Read the terms for your product before you automate this."
---

*Google's documentation and terms were read on December 31, 2026. On the same day we studied 7,221 of these links in public files. We did not open any of them.*

You asked Gemini for sources, or ran a tool built on it, and every citation looks like this:

```text
https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQ...
```

It is a temporary Google link that forwards to the real page. Google's documentation gives it up to 30 days. After that, a reader who clicks your source may get an error page, and the address does not say which page it was.

So don't publish it. Open the link yourself while it works, check that the page supports your sentence, and copy the page's own address from the browser.

On this page: [what the link is](#what-it-is), [how long it lasts](#how-long), [what we found in public files](#what-we-found), [replace the links](#replace), [when the link is dead](#dead-links), [if you build on the Gemini API](#api), and [questions](#questions).

<h2 id="what-it-is">What the link is</h2>

Gemini can search Google before it answers. Google calls this [grounding](https://ai.google.dev/gemini-api/docs/google-search?generate-content=true). The answer comes back with a list of sources, and each source has two parts: a `uri`, which is one of these links, and a `title`, which in Google's example is only the site's name, such as `uefa.com`.

The link passes through Google and lands on the publisher's page. Tools that print the `uri` as they receive it put the Google link in your text. That is why it turns up in research notes, generated reports and blog drafts.

<h2 id="how-long">How long the link lasts</h2>

We found one Google page that gives a number. It says the addresses ["remain accessible for up to 30 days"](https://docs.cloud.google.com/generative-ai-app-builder/docs/grounded-gen) after the answer is generated. That page describes the Grounded Generation API, which Google has deprecated. The current [Gemini API](https://ai.google.dev/gemini-api/docs/google-search?generate-content=true) and [Google Cloud](https://docs.cloud.google.com/gemini/platform/models/tools/grounding/grounding-with-google-search) guides to search grounding give no lifetime at all.

One project that published Gemini's sources describes the result: a link it could not trace to a real page, because it had expired or Google blocked the script, ["404s for the reader"](https://github.com/rutvishah-techolution/ContentOS/pull/1). It now removes such links before publishing.

Links can fail sooner. [Another developer](https://cennest.com/making-sense-of-the-gemini-2-5-flash-with-google-grounding-source-urls/) says they expire after a few days, and that Gemini sometimes changed a character when it copied one, which broke it at once. Treat 30 days as the most you can hope for.

<h2 id="what-we-found">What we found in public files</h2>

On December 31, 2026, GitHub's search listed about 8,800 public Markdown files containing `grounding-api-redirect`. It returned the first 953, and we read 393 of those, taking no more than ten from any one repository. Of those, 320 files from 132 repositories held real links: 7,221 different ones.

| What we counted | Result |
| --- | --- |
| Files not changed for more than 30 days | 269 of 320 |
| Links in those files | 6,172 of 7,221 |
| Links with the publisher's domain written next to them | 5,201 of 7,221 |
| Files with no other web address for any source | 169 of 320 |

If the 30-day limit holds, about 85% of these links no longer work. A link is at least as old as the last change to its file, so the count leans low. We did not test the links, because Google asks that only people open them.

The third row is the useful one. For most links, the file still names the site, so there is somewhere to start looking. For the rest, we found no domain next to the link. Some had a short name or "Source Link", and some had only the Google address.

**The code in the link is no help.** We tried to decode each one as base64, the encoding it appears to use. 7,103 decoded, and none contained a readable web address. The other 118 did not decode.

These are files that people chose to put on GitHub, many of them generated reports, and five repositories hold 27% of the links. Don't read the numbers as a rate for blogs or for Gemini answers in general.

<h2 id="replace">Replace the links while they work</h2>

1. **List them.** Run the script below on your draft.
2. **Open each one in your browser.** You should land on the publisher's page.
3. **Find the passage.** A link shows that Gemini attached this page to the sentence. It does not show that the page agrees. Our source guide explains [how to check support](/blog/find-sources-ai-writing#check-support).
4. **Copy the address from the browser** and put it in place of the Google link.
5. **Save the passage and the date** in your notes. If the claim matters, [archive the page](/blog/archive-cited-sources) too. Archive the publisher's address, not the Google link.

Save this as `grounding_links.py`. It needs Python 3 and nothing else. It is made for Markdown and plain text, and it makes no requests.

```python
#!/usr/bin/env python3
"""List the temporary Google links that Gemini leaves in a draft, with what is
needed to find each page again. Reads your files only: it never opens a link.

Usage: python3 grounding_links.py FILE [FILE ...]
Exit status: 0 = none found, 1 = links to replace, 2 = could not run or read a file.
"""

import re
import sys

LINK = re.compile(r"(?:https?(?::|%3A)(?:/|%2F){2})?vertexaisearch\.cloud\.google\.com"
                  r"(?:/|%2F)grounding-api-redirect(?:/|%2F)[\w=%+/-]+", re.I)
SITE = r"((?:[a-z0-9-]+\.)+[a-z]{2,})"
# A site's name in the link's own label, just after the link, or just before it.
LABEL = re.compile(r"\[([^\[\]]*)\]\(<?$")
AFTER = re.compile(rf"""["']?>\s*{SITE}\s*<|"\s*,\s*"(?:title|domain)"\s*:\s*"{SITE}\""""
                   rf"|,\s*{SITE}\)", re.I)
BEFORE = re.compile(rf"(?<![\w@./-]){SITE}[^\w.]{{1,6}}$", re.I)
FILE_NAME = re.compile(r"\.(?:md|txt|pdf|html?|js|ts|py|go|json|css|png|jpe?g)$", re.I)


def publisher(before, after):
    label = LABEL.search(before)
    if label:
        found = re.search(rf"(?<![\w@./-]){SITE}(?![\w-])", label[1], re.I)
    else:
        found = AFTER.match(after) or BEFORE.search(before)
    name = next(filter(None, found.groups()), "").lower() if found else ""
    return "" if FILE_NAME.search(name) else re.sub(r"^www\.", "", name)


def claim(before, site):
    """The sentence in front of the link, which is usually what it supports."""
    text = re.sub(r"\[[^\[\]]*\](?:\([^)]*\)|\(<?$)", " ", before)  # links, and this link's label
    text = re.sub(r"<[^<>]*(?:>|$)|(?:https?://|vertexaisearch\.)\S+|\[[\d,^\s]*\]:?", " ", text)
    text = " ".join(re.sub(r"[*_`#>|]", " ", text).split())
    parts = re.split(r"(?<=[.!?])\s+|(?<=[\u3002\uff01\uff1f])", text)
    parts = [part.strip(" -,;:()[]{}\"'") for part in parts]
    words = [part for part in parts if re.search(r"[^\W\d_]{2}", part) and part.lower() != site]
    return re.sub(rf"\W*{re.escape(site or 'no site')}$", "", words[-1]) if words else ""


def find(text):
    """Return {link: [line numbers, publisher, sentence]}, each link once."""
    links = {}
    for number, line in enumerate(text.replace("\\/", "/").splitlines(), 1):
        end = 0
        for match in LINK.finditer(line):
            site = publisher(line[max(end, match.start() - 300):match.start()],
                             line[match.end():match.end() + 300])
            row = links.setdefault(match[0], [[], "", ""])
            row[0].append(number)
            row[1] = row[1] or site
            row[2] = row[2] or claim(line[max(0, match.start() - 900):match.start()], row[1])
            end = match.end()
    return links


def main(paths):
    if not paths or paths[0].startswith("-"):
        print(__doc__, file=sys.stderr)
        return 2
    total = unread = 0
    for path in paths:
        try:
            with open(path, "rb") as handle:
                data = handle.read()
        except OSError as error:
            print(f"NOT READ  {path}: {error.strerror}")
            unread += 1
            continue
        wide = data[:2] in (b"\xff\xfe", b"\xfe\xff")
        links = find(data.decode("utf-16" if wide else "utf-8", "replace"))
        total += len(links)
        for link, (lines, site, words) in links.items():
            where = ",".join(map(str, dict.fromkeys(lines)))
            print(f"{path}:{where}  {site or 'publisher not named'}")
            print(f"  text:   {words[:200] or '(no words before the link)'}")
            if site:
                print(f"  search: site:{site} {' '.join(words.split()[:12])}".rstrip())
            print(f"  link:   {link}")
    print(f"{total} temporary link{'' if total == 1 else 's'} to replace")
    return 2 if unread else int(total > 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
```

```bash
python3 grounding_links.py draft.md
```

Each different link is listed once, with every line it is on, the publisher if the text names one, the sentence in front of it, and a search to try:

```text
draft.md:3  energy.gov
  text:   Heat pumps can cut heating bills.
  search: site:energy.gov Heat pumps can cut heating bills.
  link:   https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQ...
1 temporary link to replace
```

The script exits with status `0` when it finds none, `1` when there are links to replace, and `2` when it could not run or read a file. In a publishing step, continue only on `0`. It guesses the publisher and the sentence from the words on the same line, and it can pick the wrong ones. Check both against your draft before you search.

<h2 id="dead-links">When the link is already dead</h2>

- **Check that it was copied correctly.** If the link is only days old, compare it with the one in the original answer. A single changed character breaks it.
- **Start with the publisher.** Search for `site:energy.gov` plus the main words of your sentence. Look for a page that says it, not only one on the same subject.
- **Look for the original answer.** The app or log it came from may show page titles or the searches Gemini ran. Those narrow the search.
- **Don't ask a new chat which page it was.** It has no record of where the old link went, so its answer is a guess.
- **If nothing turns up, treat the sentence as unsourced.** Find another source, narrow the claim, or cut it. Don't link the publisher's home page as if it were the evidence.

<h2 id="api">If you build on the Gemini API</h2>

The fix you will see most often is a short function that requests each link and saves the address it forwards to. [One guide](https://cennest.com/making-sense-of-the-gemini-2-5-flash-with-google-grounding-source-urls/) recommends it, and it works technically. Before you copy it, read two things from Google:

- **The documentation.** The page that gives the 30 days also says the link "must be directly accessed by the end users and must not be queried programmatically through automated means." If Google detects automated access, the service "might stop providing the redirection URIs."
- **The terms.** The [Gemini API terms](https://ai.google.dev/gemini-api/terms) name "using programmatic or automated means to collect Links" from grounded answers as a violation. They also limit what you may store and for how long. Google Cloud has [similar terms](https://cloud.google.com/terms/service-terms).

We are not lawyers, and the deprecated page may not describe your product. If you depend on resolving links in bulk, ask Google in writing. What you can do without that:

- **Show the link to the person who asked,** with the site's name, soon after the answer. That is the use Google describes.
- **Make a person replace the links** before anything is published. Run the script above as the last check.
- **Look at the response you get now.** Google's current example for its [Interactions API](https://ai.google.dev/gemini-api/docs/google-search) shows the publisher's own address in each citation. We did not call the API to confirm it, and [the developer of big-AGI](https://github.com/enricoros/big-AGI/issues/1114) reports Google links in Deep Research answers.
- **Prefer a search tool that returns the page's own address** when your agent writes for publication. Run one search and look at the links before you build on it.

Then give the agent a rule, in `AGENTS.md`, `CLAUDE.md` or your system prompt:

```markdown
## Source links

- Never put a vertexaisearch.cloud.google.com link in a draft as a source.
- If a search tool returns one, write the publisher's name and
  [NEEDS SOURCE], and list the link for a person to open.
- Do not guess the page's address from its title or publisher.
```

The last line matters. An agent that knows the site and the topic can write an address that looks right and does not exist. A [check that opens every cited page](/blog/stop-ai-inventing-citations#pre-publish-check) catches that.

Other tools leave different traces. Our guide to [AI citation codes](/blog/ai-citation-markers) covers `oaicite`, `turn0search0`, `[cite_start]` and more, and its checker also points out these Google links.

<h2 id="where-citeguild-fits">Where CiteGuild fits</h2>

CiteGuild is a free index of articles published by its members, which writing agents [search over MCP or an API](/blog/find-sources-ai-writing#search-with-mcp). Each result carries the article's own address. It is not web search, and it will not find the page behind an old Gemini link. Membership is in early access through [the waitlist](/waitlist).

<h2 id="questions">Questions</h2>

### What is vertexaisearch.cloud.google.com?

It is a Google Cloud address. When it is followed by /grounding-api-redirect/ and a long code, it is a source link from a Gemini answer that used Google Search. Opening it forwards you to the publisher's page.

### Is a grounding-api-redirect link safe to open?

The link itself belongs to Google, but it leads to another website, and you cannot see which one from the address. Check the address bar after it opens, as you would with any short link.

### How long do grounding-api-redirect links work?

Up to 30 days, according to the one Google page we found that gives a number. That page describes an API that Google has since deprecated, and the current Gemini guides we read give no lifetime. Replace the link the day you get it.

### Can I decode the link to find the original URL?

Not as far as we could tell. We decoded the codes from 7,103 public links as base64, and none contained a readable web address.

### Can I resolve the links with a script?

It works technically, and many projects do it. But Google's page says the links must be opened by the end user and must not be queried by automated means, and that Google might stop providing them if it detects automated access. Read the terms for your product before you automate this.
