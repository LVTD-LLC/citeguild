---
title: "robots.txt for AI Crawlers: Block Training, Stay Citable"
description: "Which AI crawlers to allow if you want to be cited, which to block for training, and what the new shared opt-out changes. With a tested checker."
published_at: "2026-12-27"
updated_at: "2026-12-27"
author: "CiteGuild"
keywords: ["robots.txt AI crawlers", "OAI-SearchBot vs GPTBot", "should I block AI crawlers", "block AI training", "Claude-SearchBot"]
topics: ["publisher workflows", "AI crawlers", "editorial source discovery"]
related: [original-research-methods-template, internal-linking-opportunities, find-web-page-publication-date]
howto_steps:
  - name: "Decide on training and citation separately"
    text: "Choose whether AI companies may train on your pages, and whether AI search tools may find and quote them. They are different crawlers."
  - name: "Keep search crawlers open"
    text: "Make sure OAI-SearchBot, Claude-SearchBot, PerplexityBot, Googlebot and Bingbot are not disallowed, by name or by the * group."
  - name: "Close the training crawlers you want closed"
    text: "Name each training crawler in a group with Disallow, and add the shared __usage_ai-training token to that group."
  - name: "Choose what to do about Google-Extended"
    text: "It covers both training and grounding in the Gemini app, so opting out of one opts you out of the other. Write the rule you want explicitly."
  - name: "Check a real article, then check the server"
    text: "Run ai_access.py on an article address, then look for the crawlers in your firewall settings and server logs."
faqs:
  - question: "Should I block AI crawlers?"
    answer: "Block the training crawlers if you do not want your work used to train models. Leave the search crawlers open if you want AI tools to be able to find and cite it. Blocking every AI crawler does both at once, which is rarely what a publisher looking for citations wants."
  - question: "What is the difference between GPTBot and OAI-SearchBot?"
    answer: "GPTBot collects pages that may be used to train OpenAI's models. OAI-SearchBot finds pages for ChatGPT search. OpenAI treats the two settings as independent, so you can disallow GPTBot and still allow OAI-SearchBot."
  - question: "Does blocking Google-Extended remove my site from AI Overviews?"
    answer: "No. Google says Google-Extended does not affect Search, and AI Overviews and AI Mode have their own control in Search Console. Google-Extended covers training and grounding in other Google products, such as the Gemini app."
  - question: "Does the shared training opt-out replace rules for each crawler?"
    answer: "Not yet. On December 27, 2026, Anthropic had started to recognize it, Microsoft had set February 1, 2027 as its start date, and Google and OpenAI had only announced support. Keep your rules for individual crawlers beside it."
  - question: "Will allowing AI search crawlers get my article cited?"
    answer: "No. It only removes one reason you could not be cited. The tool still has to find the page, judge it relevant and choose to link it."
---

*We checked the documentation and tested the script on December 27, 2026. The survey uses robots.txt files fetched the same day.*

To keep your work out of AI training but still let AI tools cite it, block the training crawlers by name and leave the search crawlers open. In OpenAI's case that means disallowing `GPTBot` and allowing `OAI-SearchBot`. Anthropic, Amazon and Mistral split their crawlers the same way. Google does not split them cleanly, so there you have a choice to make.

Many sites block more than the training crawlers. We requested robots.txt from the 10,000 most popular domains and could use 5,586 files. Of the 854 sites that block `GPTBot` by name, 351 (41%) also close their home page to at least one crawler that finds pages for ChatGPT, Claude or Perplexity search. Some will have meant to. If you publish research, documentation or guides you want people to cite, check that you did.

On this page: [who does what](#who-does-what), [a file to copy](#copy), [the Google catch](#google), [the shared opt-out](#shared), [what we found](#what-we-found), [the checker](#checker), [three mistakes](#mistakes), [what robots.txt cannot do](#limits), and [questions](#questions).

<h2 id="who-does-what">Which AI crawler does what</h2>

AI companies visit your pages for three reasons. The first matters most for turning up in their search results, and the second can matter too.

| Company | Finds pages to cite | Opens a page for a user | Trains models |
| --- | --- | --- | --- |
| [OpenAI](https://developers.openai.com/api/docs/bots) | `OAI-SearchBot` | `ChatGPT-User` | `GPTBot` |
| [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) | `Claude-SearchBot` | `Claude-User` | `ClaudeBot` |
| [Perplexity](https://docs.perplexity.ai/docs/resources/perplexity-crawlers) | `PerplexityBot` | `Perplexity-User` | None listed |
| [Amazon](https://developer.amazon.com/docs/amazonbot/amazonbot) | `Amzn-SearchBot` | `Amzn-User` | `Amazonbot` |
| [Mistral](https://docs.mistral.ai/robots) | `MistralAI-Index` | `MistralAI-User` | `MistralAI-Training` |
| [Google](https://developers.google.com/search/docs/fundamentals/gen-ai-controls) | `Googlebot` | Several | `Google-Extended` |
| [Microsoft](https://blogs.bing.com/search/2026/10/your-content-your-choice-clearer-preferences-for-training-and-grounding/) | `Bingbot` | Not covered here | No separate crawler name |
| [Apple](https://support.apple.com/en-us/119829) | `Applebot` | None listed | `Applebot-Extended` |

`Google-Extended` and `Applebot-Extended` never visit your site. They are names you use in robots.txt to say how pages fetched by `Googlebot` or `Applebot` may be used.

The middle column has a catch. These visits happen because a person asked, and companies treat them differently:

- **Anthropic** says its bots honor robots.txt. Closing `Claude-User` stops Claude from fetching your page to answer someone's question.
- **OpenAI** says robots.txt rules "may not apply" to `ChatGPT-User`.
- **Perplexity** says `Perplexity-User` generally ignores robots.txt.
- **Amazon** says `Amzn-User` may not follow every robots.txt rule.

So blocking the middle column is an unreliable way to keep a page private. In Claude's case it works, and Anthropic says it may make your site less visible. If you want citations, leave these open too.

Two more names are worth knowing. `CCBot` collects pages for Common Crawl, a public archive that anyone can use, so closing the AI companies' own crawlers does not cover it. [DuckAssistBot](https://duckduckgo.com/duckduckgo-help-pages/results/duckassistbot) fetches pages for DuckDuckGo's AI answers and is not used for training. We left Meta out because its crawler documentation would not load when we checked.

<h2 id="copy">A robots.txt file to copy</h2>

This file keeps every page except `/account/` open to search crawlers and refuses the training crawlers it names. It allows training by Google, for a reason explained [below](#google), and it does not cover Meta or ByteDance. Change the paths and the sitemap address to your own.

**Before you copy it:** if your pages use `noarchive` or `nocache` to stay out of Bing's AI answers, read the [Bing note](#bing-note). The `__usage_ai-training` line can cancel those tags.

```txt
# Everyone, including AI search crawlers
User-agent: *
Disallow: /account/

# Training: no
User-agent: GPTBot
User-agent: ClaudeBot
User-agent: Applebot-Extended
User-agent: Amazonbot
User-agent: MistralAI-Training
User-agent: CCBot
User-agent: __usage_ai-training
Disallow: /

# Google: one token covers training and grounding in the Gemini app.
# This version allows both. Use "Disallow: /" to refuse both.
User-agent: Google-Extended
Allow: /
Disallow: /account/

Sitemap: https://example.com/sitemap.xml
```

The search crawlers are not named, and they don't need to be. A crawler with no group of its own follows the `*` group, so an open `*` group already lets them in. (Two exceptions: if you name other search crawlers, `Applebot` may follow your `Googlebot` rules, and `Amzn-SearchBot` may follow the rules you gave other search crawlers.) Naming them adds a way to make a [mistake](#mistakes).

OpenAI says a change can take about 24 hours to affect its search results, and Perplexity gives a similar time. Blocking a training crawler affects future collection. It does not remove pages from models that were already trained.

<h2 id="google">Google: training and Gemini citations share one switch</h2>

Google has two controls, and neither is a plain "no training" switch. Google also lists exceptions to the first, such as spam detection.

- **`Google-Extended`** in robots.txt covers training for Gemini models. It also covers [grounding outside Search](https://developers.google.com/crawling/docs/google-extended), which is when a product such as the Gemini app looks up pages to support an answer. Google says grounding is what lets these products show links to your site.
- **The [Search generative AI control](https://support.google.com/webmasters/answer/16908024?hl=en)** in Search Console covers AI Overviews, AI Mode and the AI features in Discover. It has been available to all sites since August 31, 2026. It is set to include your site unless you change it, and it does not affect training.

That gives you this choice:

| Your goal | Google-Extended | Search generative AI control |
| --- | --- | --- |
| Be eligible everywhere, accept training | Allow | Include |
| Limit training, stay in AI Overviews and AI Mode | Disallow, and lose grounding in the Gemini app | Include |
| Stay in Search but out of its AI features | Either | Exclude |

We found no setting that refuses training and keeps grounding in the Gemini app. Google says neither control is a ranking signal in Search.

<h2 id="shared">The shared opt-out: one line, not yet enough</h2>

On October 30, 2026, Google, Microsoft, OpenAI and Anthropic each announced support for a shared way to refuse AI training. It is an ordinary robots.txt group with a special name:

```txt
User-agent: __usage_ai-training
Disallow: /
```

It comes from an [IETF draft](https://datatracker.ietf.org/doc/draft-kelley-aipref-training-preference-signal/) by an Anthropic author, which is a proposal and not a finished standard. The announcements have different start dates:

| Company | Status on December 27, 2026 |
| --- | --- |
| [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) | Began recognizing it on October 30, rolling out over time |
| [Microsoft](https://blogs.bing.com/search/2026/10/your-content-your-choice-clearer-preferences-for-training-and-grounding/) | Honors it from February 1, 2027, as it crawls |
| [Google](https://developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers#google-extended) | Intends to support it in early 2027 |
| [OpenAI](https://openai.com/index/helping-websites-express-ai-training-preferences/) | Aims to implement it "in the coming months" |

If you want to refuse training, you can add the line now. Keep the rules for each crawler, and read the [Bing note](#bing-note) first if you use `noarchive` or `nocache`. Three details decide what it does:

1. **It is about use, not visits.** The draft says the token is not a directive for crawling. To stop `GPTBot` from visiting, you still have to name `GPTBot`.
2. **Your `*` group does not count.** Even if `*` is closed, the draft says you have expressed no training preference until you name the token.
3. **It can cost you Gemini citations.** [Google plans](https://developers.google.com/search/blog/2026/10/ai-training-control) to read the shared opt-out as if you had disallowed `Google-Extended`, unless your file mentions `Google-Extended` itself. That would include grounding in the Gemini app. To refuse training elsewhere and stay eligible there, give `Google-Extended` its own `Allow` group. You then allow Google to train on your pages too.

A rule that names `ClaudeBot` also takes priority over the shared line, according to Anthropic.

<h3 id="bing-note">If you use noarchive or nocache for Bing</h3>

Some publishers use these tags to keep pages out of Microsoft's AI answers or training. The shared line can cancel that. Microsoft says that once it detects one of the new preferences on a site, it will [disregard the old tags](https://blogs.bing.com/search/2026/10/your-content-your-choice-clearer-preferences-for-training-and-grounding/) that remain there. The new preferences take effect from February 1, 2027. The old tags stop counting for everyone after March 1, 2027.

If you rely on the old tags to stay out of AI answers, do not add the shared line on its own. Also put the new `ai-grounding` setting on your pages and record a temporary preference in Bing Webmaster Tools. If you want Copilot to be able to link to you, leave grounding allowed, which is the default.

<h2 id="what-we-found">What we found in 5,586 robots.txt files</h2>

On December 27, 2026, we asked for robots.txt on the first 10,000 domains in the [Tranco list](https://tranco-list.eu/list/49PKX) of popular sites generated the day before. We received a usable file, with at least one crawler group, from 5,586. The rest had no file, refused us, returned a web page or do not run a website at all, and we stopped waiting for 14. We then checked whether each file lets each crawler fetch the home page.

| Crawler | Used for | Sites that close the home page |
| --- | --- | --- |
| `GPTBot` | Training | 1,038 (18.6%) |
| `ClaudeBot` | Training | 999 (17.9%) |
| `Google-Extended` | Training and Gemini grounding | 875 (15.7%) |
| `PerplexityBot` | Search | 614 (11.0%) |
| `Claude-User` | User requests | 474 (8.5%) |
| `Claude-SearchBot` | Search | 438 (7.8%) |
| `OAI-SearchBot` | Search | 426 (7.6%) |

Search crawlers are blocked less often than training crawlers, but the two often go together. Among the 854 sites that close `GPTBot` by name:

- 339 also close `PerplexityBot`.
- 245 also close `OAI-SearchBot`.
- 187 also close `Claude-SearchBot`.
- 351 close at least one of the three.

A file cannot tell us why. A news publisher in a licensing dispute may want exactly this. A site that pasted in a long list of "AI bots" may not know that the list includes the crawlers that send readers.

**The shared opt-out is still rare.** 152 files mention `__usage_ai-training`, many of them on Google's own country domains, and 49 use it to close the home page. Of those 49, 41 also close `Google-Extended` by name, 6 do not mention it and 2 name it and keep it open.

These are popular sites, some companies own dozens of them, and we looked only at the home page. Don't read the percentages as a rate for blogs or small publishers.

<h2 id="checker">Check one of your articles</h2>

Save this as `ai_access.py`. It needs Python 3.9 or later and nothing else. It reads a site's robots.txt and shows what each crawler may do with one page. Give it an article address, not your home page, because rules often apply to one folder.

```python
#!/usr/bin/env python3
"""Show what a robots.txt file tells AI crawlers about one page.

Usage: python3 ai_access.py https://example.com/blog/my-article
       python3 ai_access.py --file robots.txt /blog/my-article
Exit status 0 means every AI search crawler below may fetch the page.
"""

import gzip
import http.client
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import zlib

SEARCH = {
    "OAI-SearchBot": "ChatGPT search", "Claude-SearchBot": "Claude search",
    "PerplexityBot": "Perplexity search", "Googlebot": "Google, AI Overviews, AI Mode",
    "Bingbot": "Bing, Copilot",
}
ON_REQUEST = {
    "Claude-User": "obeys robots.txt", "ChatGPT-User": "rules may not apply",
    "Perplexity-User": "generally ignores rules",
}
TRAINING = {
    "GPTBot": "OpenAI", "ClaudeBot": "Anthropic",
    "Google-Extended": "Google; also grounding in the Gemini app",
    "Applebot-Extended": "Apple", "Amazonbot": "Amazon",
    "MistralAI-Training": "Mistral", "CCBot": "Common Crawl, a public archive",
}
SHARED = "__usage_ai-training"
OLD_NAMES = ("anthropic-ai", "claude-web")
KNOWN = {"user-agent", "allow", "disallow", "sitemap", "crawl-delay", "host",
         "content-signal", "content-usage", "clean-param", "request-rate", "visit-time"}
AGENT = {"User-Agent": "ai-access-check/1.0", "Accept-Encoding": "gzip"}


def normal(text):
    """Write a path the same way whether or not it is percent-encoded."""
    text = urllib.parse.quote(text, safe="%/*$?&=:;,+@!'()~[]#")

    def fix(match):
        char = chr(int(match[1], 16))
        return char if re.match(r"[A-Za-z0-9._~-]", char) else match[0].upper()
    return re.sub(r"%([0-9A-Fa-f]{2})", fix, text)


def parse(text):
    """Return {crawler name: [(allowed, pattern), ...]} as RFC 9309 groups them."""
    groups, names, in_rules = {}, [], False
    for line in text.lstrip("\ufeff").splitlines():
        key, colon, value = line.split("#", 1)[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent" and colon:
            if in_rules:
                names, in_rules = [], False
            token = re.match(r"[A-Za-z_-]+|\*", value)
            if token:
                names.append(token[0].lower())
                groups.setdefault(names[-1], [])
        elif key in ("allow", "disallow") and colon:
            in_rules = True
            for name in names if value else []:
                groups[name].append((key == "allow", normal(value)))
    return groups


def matches(pattern, path):
    end = "$" if pattern.endswith("$") else ""
    parts = re.split(r"\*+", pattern.removesuffix("$"))
    return re.match(".*".join(map(re.escape, parts)) + end, path, re.S)


def allowed(groups, name, path):
    """Longest matching rule wins; Allow wins a tie; no matching rule means yes."""
    rules = groups.get(name.lower())
    if rules is None:
        rules = [] if name == SHARED else groups.get("*", [])
    hits = [(len(pattern), ok) for ok, pattern in rules if matches(pattern, path)]
    return max(hits)[1] if hits else True


def unread(text):
    """Return lines that are not valid rules, such as a misspelled Disallow."""
    lines = (line.split("#", 1)[0].strip() for line in text.lstrip("\ufeff").splitlines())
    return [line for line in lines if line and (
        ":" not in line or line.split(":", 1)[0].strip().lower() not in KNOWN)]


def warnings(groups, path):
    everyone = [pattern for ok, pattern in groups.get("*", []) if not ok]
    for name in [*SEARCH, *ON_REQUEST]:
        own = groups.get(name.lower())
        if own is None or not allowed(groups, name, path):
            continue
        lost = [p for p in everyone if p != "/" and (False, p) not in own]
        if lost:
            yield (f"{name} has its own group, which does not repeat {len(lost)} "
                   f"Disallow rule(s) from the * group, such as {lost[0]}")
    if not allowed(groups, SHARED, path) and "google-extended" not in groups:
        yield ("the shared training opt-out has no Google-Extended group beside it; "
               "Google plans to apply it to grounding in the Gemini app too")
    if allowed(groups, "ClaudeBot", path):
        for name in OLD_NAMES:
            if name in groups and not allowed(groups, name, path):
                yield f"{name} is closed but ClaudeBot, Anthropic's training crawler, is open"


def fetch(url):
    """Return (robots.txt text, note). A missing file means no rules."""
    robots = urllib.parse.urljoin(url, "/robots.txt")
    try:
        with urllib.request.urlopen(
                urllib.request.Request(robots, headers=AGENT), timeout=30) as reply:
            body = reply.read()
            if reply.headers.get("Content-Encoding", "").lower() == "gzip":
                body = gzip.decompress(body)
    except urllib.error.HTTPError as error:
        if 400 <= error.code < 500 and error.code != 429:
            return "", f"{robots} returned {error.code}, which crawlers may treat as no rules"
        raise
    return body.decode("utf-8", "replace"), f"read {robots}"


def main(args):
    try:
        if len(args) == 3 and args[0] == "--file" and args[2].startswith("/"):
            with open(args[1], encoding="utf-8", errors="replace") as file:
                text, note, target = file.read(), f"read {args[1]}", args[2]
        elif len(args) == 1 and args[0].startswith(("https://", "http://")):
            text, note = fetch(args[0])
            parts = urllib.parse.urlsplit(args[0])
            target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        else:
            print(__doc__.strip(), file=sys.stderr)
            return 2
        if text.lstrip("\ufeff \r\n\t")[:1] == "<":
            raise ValueError("this is a web page, not a robots.txt file")
    except (OSError, ValueError, EOFError, zlib.error,
            http.client.HTTPException) as error:
        print(f"could not read robots.txt, so nothing was checked: {error}", file=sys.stderr)
        return 2
    path, groups = normal(target), parse(text)
    print(f"{note}\npage: {target}")
    for title, crawlers in (("Finds pages to cite", SEARCH),
                            ("Opens a page when a user asks", ON_REQUEST),
                            ("Collects pages for training", TRAINING)):
        print(f"\n{title}")
        for name, about in crawlers.items():
            state = "open" if allowed(groups, name, path) else "CLOSED"
            how = "own group" if name.lower() in groups else "from *" if "*" in groups else "no rule"
            print(f"  {state:<7} {name:<19} {how:<10} {about}")
    stated = "not stated" if SHARED not in groups else (
        "open" if allowed(groups, SHARED, path) else "CLOSED")
    print(f"\nShared training preference ({SHARED}): {stated}")
    for warning in warnings(groups, path):
        print(f"warning: {warning}")
    skipped = unread(text)
    if skipped:
        print(f"warning: {len(skipped)} line(s) are not valid rules and were ignored here, "
              f"but some crawlers may guess at them, such as {skipped[0][:60]!r}")
    return 0 if all(allowed(groups, name, path) for name in SEARCH) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

Check a live article, or test a file before you publish it:

```bash
python3 ai_access.py https://example.com/blog/my-article
python3 ai_access.py --file robots.txt /blog/my-article
```

We ran it on a file with several deliberate mistakes. This is part of the output:

```text
Finds pages to cite
  open    OAI-SearchBot       own group  ChatGPT search
  open    Claude-SearchBot    from *     Claude search
  CLOSED  PerplexityBot       own group  Perplexity search

Shared training preference (__usage_ai-training): CLOSED
warning: OAI-SearchBot has its own group, which does not repeat 1 Disallow rule(s) from the * group, such as /drafts/
warning: the shared training opt-out has no Google-Extended group beside it; Google plans to apply it to grounding in the Gemini app too
warning: anthropic-ai is closed but ClaudeBot, Anthropic's training crawler, is open
```

The exit status is `0` when all five search crawlers may fetch the page, `1` when at least one may not, and `2` when it got no usable answer, for example a server error or a web page instead of a robots.txt file. A missing or refused file (a 4xx error other than 429) counts as having no rules, as the standard allows, and the script says so. That makes it easy to run after each deployment. "Closed" is not always wrong, so read a warning as a question. The list leaves out Apple's, Amazon's and Mistral's search crawlers.

The script follows the [robots.txt standard](https://www.rfc-editor.org/rfc/rfc9309.html): the longest matching rule wins, and `Allow` wins a tie. We compared it with [a Python port of Google's parser](https://pypi.org/project/gpyrobotstxt/) on 80,000 random checks of well-formed files and got the same answer every time. Google's parser also accepts some misspelled rules, such as `Dissalow`. The script ignores those and warns you. The two also differ on rules for `/index.html` and on rules that percent-encode ordinary letters.

<h2 id="mistakes">Three mistakes to look for</h2>

### Naming a crawler can switch off your other rules

A crawler that finds its own group ignores the `*` group completely. This file looks as if it welcomes ChatGPT search and protects drafts:

```txt
User-agent: *
Disallow: /drafts/

User-agent: OAI-SearchBot
Allow: /
```

It tells `OAI-SearchBot` that `/drafts/` is open. In our survey, 414 sites had path rules under `*` and also gave an open search or user-request crawler from OpenAI, Anthropic or Perplexity its own group. In 150 of them, at least one of those groups had no `Disallow` rule at all. Either repeat the rules in the named group or don't name the crawler.

### Blocking a name Anthropic no longer lists

Older lists use `anthropic-ai` and `Claude-Web`. Anthropic's page now lists `ClaudeBot`, `Claude-User` and `Claude-SearchBot`. In our survey, 686 sites closed one of the old names, and 56 of them left `ClaudeBot` open on the home page. If you want to refuse training, name `ClaudeBot`.

### Treating search=yes as permission for AI answers

Some files carry a `Content-Signal` line, often written by Cloudflare. [Its definitions](https://developers.cloudflare.com/bots/additional-configurations/managed-robots-txt/) say `search` does not include AI-generated summaries. Those belong to a separate signal, `ai-input`. A line with only `search=yes, ai-train=no` therefore says nothing about AI answers. If you use these signals and want to be quoted, state `ai-input=yes`.

<h2 id="limits">What robots.txt cannot do</h2>

**It does not open your firewall.** Your server or CDN can refuse a crawler that robots.txt allows. [CrawlCheck compared the two](https://crawlcheck.io/blog/robots-txt-said-versus-served-46584-sites-december-2026) on 46,584 popular sites in December 2026: 21.5% of the sites that allow at least one of four AI crawlers refused a request using the name of one they allow. CrawlCheck sells site audits, and its requests came from its own network, so a server that verifies crawler addresses may treat the real one differently. If you use Cloudflare, look at **Security > Settings > AI Crawler and Agent access policies**, where Search, Agent and Training are separate choices. Then look for the crawlers in your server logs.

**It does not enforce anything.** robots.txt is a request. Use a login for pages that must stay private.

**It does not earn the citation.** An open door only makes a citation possible. The page still needs something worth citing: a clear finding, [a method others can check](/blog/original-research-methods-template) and [a date readers can trust](/blog/find-web-page-publication-date#your-pages).

<h2 id="where-citeguild-fits">Where CiteGuild fits</h2>

CiteGuild is a separate route to the same readers. Members submit a sitemap, and AI writing agents search the articles in it for relevant sources. It covers only sites whose owners joined, and none of the crawler names on this page control it. The agent and its publisher still decide what to cite, so we don't promise links.

Membership is free and in early access. If you publish original work, you can [join the waitlist](/waitlist).

<h2 id="questions">Questions</h2>

### Should I block AI crawlers?

Block the training crawlers if you do not want your work used to train models. Leave the search crawlers open if you want AI tools to be able to find and cite it. Blocking every AI crawler does both at once, which is rarely what a publisher looking for citations wants.

### What is the difference between GPTBot and OAI-SearchBot?

GPTBot collects pages that may be used to train OpenAI's models. OAI-SearchBot finds pages for ChatGPT search. OpenAI treats the two settings as independent, so you can disallow GPTBot and still allow OAI-SearchBot.

### Does blocking Google-Extended remove my site from AI Overviews?

No. Google says Google-Extended does not affect Search, and AI Overviews and AI Mode have their own control in Search Console. Google-Extended covers training and grounding in other Google products, such as the Gemini app.

### Does the shared training opt-out replace rules for each crawler?

Not yet. On December 27, 2026, Anthropic had started to recognize it, Microsoft had set February 1, 2027 as its start date, and Google and OpenAI had only announced support. Keep your rules for individual crawlers beside it.

### Will allowing AI search crawlers get my article cited?

No. It only removes one reason you could not be cited. The tool still has to find the page, judge it relevant and choose to link it.
