---
title: "Outbound Links in AI-Written Posts: A Link Policy for Writing Agents"
description: "A link policy for AI writing agents: link the page behind each claim, write descriptive anchors, pick rel values by relationship and lint the draft."
published_at: "2026-12-15"
updated_at: "2026-12-27"
author: "CiteGuild"
keywords: ["outbound links in blog posts", "external links best practices", "how many external links per blog post", "AI writing agent link policy", "nofollow vs sponsored"]
topics: ["AI writing agents", "outbound links", "editorial workflows"]
related: [stop-ai-inventing-citations, ai-citation-markers, internal-linking-opportunities]
howto_steps:
  - name: "Link only where a sentence needs support"
    text: "Give the agent one reason to add an external link: the sentence states a fact, figure or quote a reader may want to check, or names a tool the reader will need. Do not add links to reach a count."
  - name: "Link the page that supports the sentence"
    text: "Cite the specific page that contains the supporting passage, not the publisher's homepage or a search results page, and strip tracking parameters from the URL."
  - name: "Write anchor text that names the destination"
    text: "Use a short phrase that tells the reader what the linked page is. Avoid click here, read more and bare URLs, and do not put two links next to each other."
  - name: "Choose the rel value by relationship"
    text: "Leave ordinary editorial citations without a rel value. Use sponsored for paid or affiliate links, ugc for links that users add, and nofollow when you do not trust the page you must link."
  - name: "Lint the draft before publishing"
    text: "Run check_links.py on the final Markdown draft. Fix every FIX line, review the NOTE lines, and treat the external link count as information rather than a target."
faqs:
  - question: "How many external links should a blog post have?"
    answer: "There is no correct number. Google's link guidance says there is no magical ideal number of links a page should contain. Link each claim a reader may want to check and each tool or document the reader will need, then stop. A count only helps as a smell test for padding."
  - question: "Should external links in a blog post be nofollow?"
    answer: "Not by default. Google says to use nofollow only when you do not trust the source, not for every external link. Ordinary editorial citations need no rel value. Paid or affiliate links should be marked sponsored, and links that users add should be marked ugc."
  - question: "Can an AI agent add rel attributes in Markdown?"
    answer: "Standard Markdown link syntax has no rel attribute. Either write that link as an HTML anchor element in the draft, if your publishing system keeps raw HTML, or have the agent list sponsored and user-submitted links in its handoff so a person sets the attribute in the CMS."
  - question: "Is it bad to link to competitors?"
    answer: "Not when the competitor's page is the best support for the sentence, such as its own pricing or documentation for a claim about its product. Linking the primary source is more accurate than paraphrasing a third party's summary of it."
  - question: "Does CiteGuild ask writers to add links to member articles?"
    answer: "No. CiteGuild returns candidate articles to writing agents and never inserts or requires a link. Whether to cite a result is the writer's editorial choice, and Google's spam policies list excessive link exchanges and automated link creation as link spam."
---

*Google's link guidance on this page was checked on December 15, 2026. The script was tested the same day against sample drafts and against this article's own Markdown source.*

Ask a writing agent to "add sources" and it will add links. Ask it how many, and it will give you a number, usually something like two to five external links per thousand words. The number is not from Google. Google's own [link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) say there is "no magical ideal number of links a given page should contain."

The useful question is not how many links a post needs. It is which sentences need one, which page each should point to, what the link should say and what relationship it declares. Those are rules an agent can follow and a script can partly check. This guide gives you both: a short link policy to put in your agent's instructions, and a standard-library Python check that reviews the links in a Markdown draft before it is published.

On this page: [when to link](#when-to-link), [which page to link](#which-page), [anchor text](#anchor-text), [rel values](#rel-values), [links an agent must not add](#never-add), [the agent policy](#agent-policy), [the link check](#link-check), [reading the results](#reading-results), and [questions](#questions).

<h2 id="when-to-link">1. Link where a sentence needs support</h2>

An external link earns its place in one of three ways:

- **It supports a claim.** The sentence states a figure, a date, a quote, a finding or a product fact that a careful reader may want to check.
- **It hands the reader something they need.** The sentence tells the reader to install a tool, read a specification or use a template that lives somewhere else.
- **It credits the origin.** You are building on someone's idea, data or example and the reader should be able to see the original.

Everything else is decoration. "As many experts agree" with a link to a general article on the topic adds a link without adding support. Agents produce this pattern because they are asked to cite sources and the cheapest way to comply is to attach a related page. The [guide to stopping invented citations](/blog/stop-ai-inventing-citations) covers the stronger rule: every citation needs a recorded passage from a page the agent actually retrieved.

The practical consequence for the count: a short opinion piece may need one external link, and a technical comparison may need twenty. Both are fine if each link does one of the three jobs above.

This policy covers links to other sites. Links between your own pages have a different job, and our guide to [finding internal linking opportunities](/blog/internal-linking-opportunities) has a separate rule for them.

<h2 id="which-page">2. Link the page that supports the sentence</h2>

Point the link at the page that contains the support, not at the organization that published it.

- **Not the homepage.** "According to Google" linked to `google.com` supports nothing. Link the documentation page that says it.
- **Not a search results page or a tag archive.** Those pages change, and none of them is the source.
- **The primary page when one exists.** A vendor's own pricing page beats a blog post summarizing it. A study beats a news story about the study. If you cite the summary, say so in the sentence.
- **A clean URL.** Strip tracking parameters such as `utm_source`, `gclid` and `fbclid` that the agent picked up while browsing. They make the link longer, can attribute your readers to someone else's campaign and are not part of the source. If the draft came from a chat app, also look for [leftover citation codes](/blog/ai-citation-markers) such as `turn0search0`.
- **A section link when the page is long.** If the page has a heading anchor near the passage, link to it, so the reader lands at the evidence instead of the top of a long page.
- **A page you have saved.** Sources move and get rewritten. [Archive the page before you publish](/blog/archive-cited-sources), and keep the live link in the article until it stops working.

A homepage link is still right when the sentence names the product or organization itself, for example in a list of tools. The check below lets you mark those lines so it stops flagging them.

<h2 id="anchor-text">3. Write anchor text that names the destination</h2>

Anchor text is the visible text of the link. Google's guidance asks for anchor text that is "descriptive, reasonably concise, and relevant" to both the page it sits on and the page it links to. Its examples of bad anchors are the ones agents reach for: "click here", "read more", "website" and "article".

Google suggests a test that works well in an agent instruction: read only the anchor text, out of context, and check whether you can tell what the page is. "The 2024 Stanford evaluation of legal AI tools" passes. "This study" does not.

Three more rules from the same guidance:

- **Concise, not stuffed.** Don't cram related keywords into the anchor. Keyword stuffing is listed in Google's spam policies.
- **No chained links.** Don't put several links next to each other with nothing between them. Readers cannot tell them apart and each link loses its surrounding context.
- **Context around the link.** The words before and after the link matter. "The release notes estimate a 5% speedup" tells the reader what the linked page says before they click; "for more, see this" does not.

Bare URLs as link text fail the same test. A reader cannot tell what `https://example.com/r/88213` is about. Show the URL only when the address itself is the information, such as an API endpoint the reader must type.

<h2 id="rel-values">4. Choose the rel value by relationship</h2>

The `rel` attribute on a link declares your relationship to the page. Google's page on [qualifying outbound links](https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links) is short and specific:

| Link | rel value | Why |
| --- | --- | --- |
| An ordinary editorial citation or recommendation | none | For regular links Google should fetch and parse, "you don't need to add a `rel` attribute." |
| An advertisement, paid placement or affiliate link | `sponsored` (`nofollow` is still accepted) | Paid links that pass ranking credit are link spam unless qualified. |
| A link a user added, such as a comment or forum post | `ugc` | Recommended by Google for user-generated content links. |
| A page you must link but do not vouch for | `nofollow` | Use it "only when you don't trust the source, and not for every external link." |

Two practical points for agent pipelines:

- **Markdown has no rel.** Standard `[text](url)` syntax cannot carry the attribute. If your publishing system keeps raw HTML in Markdown, the agent can write `<a rel="sponsored" href="...">` for the rare link that needs it. If it does not, have the agent list paid, affiliate and user-submitted links in its handoff so a person sets the value in the CMS.
- **Don't blanket-nofollow.** Some templates mark every external link `nofollow` to be safe. Google's guidance says not to do this for every external link, and the attribute is there to describe the relationship, not to hedge ordinary citations.

<h2 id="never-add">5. Links an agent must never add</h2>

Google's [link spam policy](https://developers.google.com/search/docs/essentials/spam-policies#link-spam) lists the patterns. Several map directly onto things an automated writer can be asked to do:

- **Links that were paid for, in money, goods or services, without `sponsored` or `nofollow`.** That includes a link someone requested in exchange for a free product.
- **Excessive link exchanges.** "Link to me and I'll link to you" arrangements, or a partner page that exists only to cross-link.
- **Links created with automated programs or services to point at your own site.** The closest agent version is a writer that adds links to a site because a tool or brief asked it to, rather than because the sentence needs them.
- **Optimized anchor text in articles, guest posts or press releases distributed on other sites,** and paid advertorials whose links pass ranking credit.
- **A link required by a contract or terms of service** without allowing the publisher to qualify it.

Put the short version in the policy: the agent adds a link only when it serves the reader of this article, never because a partner, a tool or a brief asked for a link to a particular site.

<h2 id="agent-policy">6. Give the agent a link policy</h2>

Add this to your agent's instruction file (`AGENTS.md`, `CLAUDE.md` or the equivalent). It fits next to the no-source rule from the [citation guide](/blog/stop-ai-inventing-citations#agent-rule).

```markdown
## Outbound links
- Add an external link only when it supports a claim a reader may want to
  check, gives the reader something they need, or credits an original.
  Never add a link to reach a count or because a partner or brief asked.
- Link the specific page that supports the sentence, not a homepage,
  search page or tag archive. Prefer the primary source. Remove tracking
  parameters (utm_*, gclid, fbclid) from every URL.
- Write anchor text that names what the linked page is. Never use
  "click here", "read more", "this article" or a bare URL. Never put two
  links side by side with nothing between them.
- Ordinary citations get no rel value. List any paid, affiliate or
  user-submitted link in the handoff so it can be marked sponsored or ugc.
- After the final edit, run: python3 check_links.py draft.md --site our-site.com
  Fix every FIX line before reporting the article as ready.
```

<h2 id="link-check">7. Run the link check</h2>

Save this as `check_links.py`. It needs Python 3.9 or later and nothing else. It reads the Markdown draft, ignores code blocks and inline code, and reviews inline Markdown links, `<https://...>` autolinks and HTML anchor elements. It does not fetch anything, so it runs offline and in CI.

```python
#!/usr/bin/env python3
"""Review the links in a Markdown draft before it is published.

Usage: python3 check_links.py draft.md [--site example.com]
FIX lines block publishing (exit status 1). NOTE lines are for the editor.
Add <!-- link-ok --> to a line to skip the checks for links on that line.
"""

import re
import sys
from collections import Counter
from urllib.parse import parse_qsl, urlsplit

GENERIC = {
    "click here",
    "here",
    "read more",
    "learn more",
    "more",
    "this",
    "link",
    "this link",
    "website",
    "this website",
    "article",
    "this article",
    "this post",
    "this page",
    "source",
    "this source",
    "study",
    "this study",
    "report",
    "this report",
    "see here",
}
FENCES = ("`" * 3, "~" * 3)
TRACKING = {"fbclid", "gclid", "gbraid", "wbraid", "dclid", "msclkid", "mc_cid", "mc_eid"}
LINK = re.compile(
    r"(?<!!)\[(?P<text>[^\]]*)\]\((?P<url>[^)\s]+)(?:\s+\"[^\"]*\")?\)"
    r"|<(?P<auto>https?://[^>\s]+)>"
    r"|<a\s[^>]*?href=\"(?P<href>[^\"]+)\"[^>]*>(?P<html>.*?)</a>",
    re.I,
)


def prose_lines(text):
    """Yield (line number, line) outside code fences, with inline code removed."""
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(FENCES):
            fenced = not fenced
            continue
        if not fenced and "<!-- link-ok -->" not in line:
            yield number, re.sub(r"`[^`]*`", "", line)


def plain(value):
    return " ".join(re.sub(r"<[^>]+>|[*_`]", "", value).split()).strip(" .:;,").lower()


def main(path, site):
    fixes, notes, seen = [], [], Counter()
    for number, line in prose_lines(open(path, encoding="utf-8").read()):
        previous_end = None
        for match in LINK.finditer(line):
            url = match.group("url") or match.group("auto") or match.group("href")
            text = match.group("text") if match.group("url") else match.group("html")
            if match.group("auto"):
                text = url
            parts = urlsplit(url)
            host = (parts.hostname or "").removeprefix("www.")
            external = bool(parts.netloc) and host != site
            where = f"line {number}: {url}"
            anchor = plain(text or "")
            if previous_end is not None and not line[previous_end : match.start()].strip(" /|"):
                fixes.append(f"{where}: chained to the previous link; give each link its own words")
            previous_end = match.end()
            if not anchor:
                fixes.append(f"{where}: empty link text")
            elif anchor in GENERIC:
                fixes.append(f"{where}: generic link text '{anchor}'; name what the page is")
            elif re.fullmatch(r"(https?://)?[\w.-]+\.[a-z]{2,}(/\S*)?", anchor):
                fixes.append(f"{where}: the URL is the link text; name the page instead")
            elif len(anchor.split()) > 12:
                notes.append(f"{where}: link text is {len(anchor.split())} words; shorten it")
            if not external:
                continue
            seen[url.split("#")[0].rstrip("/")] += 1
            if parts.path in ("", "/") and not parts.query:
                fixes.append(
                    f"{where}: links a homepage; cite the page that supports the "
                    "sentence, or mark the line <!-- link-ok --> if you name the site"
                )
            keys = {key.lower() for key, _ in parse_qsl(parts.query)}
            if any(key.startswith("utm_") or key in TRACKING for key in keys):
                fixes.append(f"{where}: remove tracking parameters from the URL")
            if parts.scheme == "http":
                notes.append(f"{where}: plain http; check whether an https version exists")
    for url, count in seen.items():
        if count > 1:
            notes.append(f"{url}: linked {count} times; keep the links a reader needs")
    for line in fixes:
        print("FIX ", line)
    for line in notes:
        print("NOTE", line)
    domains = {urlsplit(url).hostname for url in seen}
    print(
        f"External links: {sum(seen.values())} across {len(domains)} site(s). "
        f"To fix: {len(fixes)}. Notes: {len(notes)}. The count is not a target."
    )
    return 1 if fixes else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    site = None
    if "--site" in args:
        index = args.index("--site")
        site = args[index + 1].lower().removeprefix("www.")
        del args[index : index + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    sys.exit(main(args[0], site))
```

Run it on the final draft, with your own domain so internal links are not treated as external:

```bash
python3 check_links.py draft.md --site our-site.com
```

It exits with status 0 when there is nothing to fix and 1 otherwise, so an agent or a CI step can refuse to publish on failure. If a line legitimately links a homepage, for example a list of tools by name, add `<!-- link-ok -->` at the end of that line. HTML comments do not display on the page, but many renderers keep them in the page source. Check yours, or strip them at build time.

<h2 id="reading-results">8. Read the results</h2>

| Result | What it means | What to do |
| --- | --- | --- |
| `FIX … generic link text` | The anchor is a phrase like "here" or "this study". | Rewrite it to name the page: the report's title, the tool's documentation page, the finding. |
| `FIX … the URL is the link text` | The reader sees an address instead of a description. | Replace it with a description unless the address itself is the point. |
| `FIX … empty link text` | The link has nothing to click or read. | Add text, or remove the link. |
| `FIX … chained to the previous link` | Two links sit side by side with only spaces between them. | Give each link its own words, or keep one. |
| `FIX … links a homepage` | A sentence cites a site's front page. | Link the page that supports the sentence, or mark the line if the sentence names the site. |
| `FIX … remove tracking parameters` | The URL carries `utm_*` or click identifiers. | Delete those parameters. |
| `NOTE … linked N times` | The same page is linked more than once. | Keep repeats only where a reader in that section needs them. |
| `NOTE … link text is N words` | The anchor runs longer than twelve words. | Shorten it to the part that names the destination. |
| `NOTE … plain http` | The link uses an unencrypted address. | Check whether an `https` version exists. |

The last line reports how many external links the draft has and how many sites they point to. That is information, not a target. A sudden jump from the agent's usual pattern is worth a look, as padding often shows up there first.

The script checks how links are written. It does not check whether the linked page supports the sentence, whether the page still exists or whether a link should be `sponsored`. Run the [pre-publish citation check](/blog/stop-ai-inventing-citations#pre-publish-check) for the first two, and keep the third in the agent's handoff. It also skips reference-style links (`[text][1]`) and link text that itself contains square brackets.

<h2 id="where-citeguild-fits">Where CiteGuild fits</h2>

CiteGuild is a source network for writing agents. Members submit sitemaps for their own sites, and agents search those articles through MCP or the API when a draft needs a source. A result is a candidate: the agent still opens the page, decides whether it supports the sentence and writes the anchor text. CiteGuild never inserts a link, never requires one and does not trade links or credits. The [source-selection guide](/blog/find-sources-ai-writing#search-with-mcp) shows how to run a first search.

When a member's published article links another member's article, CiteGuild records it as a detected citation. As of December 15, 2026, it reads links in the article body rather than navigation, headers, footers or sidebars, keeps the anchor text and removes common tracking parameters from the address. A detected citation is an observation, not proof that a search caused the link. For publishers, the [SaaS publisher page](/for/saas-link-building) explains why CiteGuild starts from relevance rather than outreach.

<h2 id="questions">Questions</h2>

### How many external links should a blog post have?

There is no correct number. Google's link guidance says there is no magical ideal number of links a page should contain. Link each claim a reader may want to check and each tool or document the reader will need, then stop. A count only helps as a smell test for padding.

### Should external links in a blog post be nofollow?

Not by default. Google says to use nofollow only when you do not trust the source, not for every external link. Ordinary editorial citations need no rel value. Paid or affiliate links should be marked sponsored, and links that users add should be marked ugc.

### Can an AI agent add rel attributes in Markdown?

Standard Markdown link syntax has no rel attribute. Either write that link as an HTML anchor element in the draft, if your publishing system keeps raw HTML, or have the agent list sponsored and user-submitted links in its handoff so a person sets the attribute in the CMS.

### Is it bad to link to competitors?

Not when the competitor's page is the best support for the sentence, such as its own pricing or documentation for a claim about its product. Linking the primary source is more accurate than paraphrasing a third party's summary of it.

### Does CiteGuild ask writers to add links to member articles?

No. CiteGuild returns candidate articles to writing agents and never inserts or requires a link. Whether to cite a result is the writer's editorial choice, and Google's spam policies list excessive link exchanges and automated link creation as link spam.
