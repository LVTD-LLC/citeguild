---
title: "Claude cite index Tags: What They Mean and How to Remove Them"
description: "What the numbers in Claude's raw cite index tags mean, how to get from a tag back to its source, and how to remove the tags from a draft or a live page."
published_at: "2027-01-02"
author: "CiteGuild"
keywords: ["claude cite index", "claude cite index bug", "claude showing cite index", "cite index meaning", "remove cite tags claude"]
topics: ["AI writing agents", "Claude", "citation verification"]
related: [ai-citation-markers, claude-fact-check-skill, stop-ai-inventing-citations]
tool: "citation-checker"
howto_steps:
  - name: "Find the tags in the source text"
    text: "Search the file itself, or the HTML of a published page, for cite index. A rendered page usually hides the tags."
  - name: "Get each source back"
    text: "Open the original conversation and find the same sentence. The first number in the tag is the position of the search result Claude used."
  - name: "Read the page"
    text: "Check that it says what the sentence says, then link it. Narrow or cut the sentence if it does not."
  - name: "Remove the tags"
    text: "Paste the draft into the checker on this page, or run the perl command on the file. Both keep the words between the tags."
  - name: "Ask for links in files"
    text: "Tell Claude to write sources as Markdown links whenever it writes a file, and search for cite index before you publish."
faqs:
  - question: "What does cite index mean in a Claude answer?"
    answer: "It is the mark Claude puts around words that come from a source. In index=\"10-1\", 10 is the number of the search result and 1 is the number of the sentence in it. The app is supposed to turn the mark into a source link before you see it."
  - question: "Is cite index a bug?"
    answer: "Seeing the tag is. Claude is told to write it, and the software around Claude should replace it. Anthropic said on December 10, 2026 that its API now does this for answer text. Tags inside files and other tool output were still being reported on January 1, 2027."
  - question: "Can I delete the tags?"
    answer: "Yes. Delete the opening and closing tag and keep the words between them. But each tag marks a claim that had a source, and the source is not in the tag. Find it first, or mark the sentence so that someone checks it."
  - question: "Why can't I see the tags on my page?"
    answer: "HTML has a cite element, so a browser treats the tag as formatting and shows only the words, usually in italics. GitHub drops the tag. Look at the source of the page instead."
  - question: "Which source is cite index 1-1?"
    answer: "Sentence 1 of the first search result or document that Claude was given. The number only means something inside that conversation, so you need the conversation to find the page."
---

*The bug reports and Anthropic's documentation were read on January 2, 2027. On the same day we counted these tags in 721 public files. We did not reproduce the problem in Claude's apps.*

You asked Claude for something that needed a web search, and the text has this in it:

```text
<cite index="10-1">The museum had 48,000 visitors in 2025.</cite>
```

Claude puts this mark around words that come from a source. The `10` is the tenth search result it was given, and the `1` is the number of a sentence in that result. You were meant to see a source link instead.

You can delete both tags and keep the words. But do one thing first: find the source. The tag does not hold an address, and once it is gone nothing shows that the sentence needed one.

If you see no tags, search for them anyway. Browsers and GitHub [hide them](#hidden), so they get published without anyone noticing.

On this page: [read the numbers](#numbers), [why you see it](#why), [where the tags hide](#hidden), [what we found in public files](#what-we-found), [find the source again](#find-the-source), [remove the tags](#remove), [if you call the API](#api), [keep them out of files](#prevent), and [questions](#questions).

<h2 id="numbers">Read the numbers</h2>

| What you see | What it means |
| --- | --- |
| `index="10-1"` | Search result 10, sentence 1. |
| `index="10-1:4"` | Search result 10, sentences 1 to 4. |
| `index="10-1,12-3"` | Two places: result 10, sentence 1, and result 12, sentence 3. |
| `index="1-17,1-18"` | Two sentences of the same source. |

Anthropic does not document this format. Its [citations page](https://platform.claude.com/docs/en/build-with-claude/citations) says only that the model writes citations "in a standardized format" that the API then converts. The reading above comes from a [published copy of a Claude system prompt](https://github.com/asgeirtj/system_prompts_leaks/blob/b805324127e6ba43fda2d1d39b4c8633d6ffe3dd/Anthropic/old/claude-4.5-sonnet.md), which Anthropic has not confirmed. It fits what others have seen: a team that [traced the tags in its own product](https://github.com/Cloudgeni-ai/opengeni/pull/6722) found that in all four affected answers, the first number was the position in the list of search results, counted from 1. We did find a few tags with a `0` in them, so treat the numbers as a strong hint, not as an exact address.

In a long conversation the count appears to go on from one search to the next, so the numbers can get high. In half of the files we read, the highest result number was 26 or more.

<h2 id="why">Why you see the tag</h2>

Claude writes the tag itself. The software around it should take the tag out and show a source. You see the raw tag when that step does not happen.

**Claude wrote a file or used a tool.** This looks like the most common cause now. The same team found that tags are converted only in ordinary answer text. Text that Claude hands to a tool, such as a reply sent through another app, is passed on as it is. [Another project](https://github.com/avibe-bot/avibe/pull/7655) reported the same on January 1, 2027: raw marks in 3 of 9 Claude chats that searched the web. A Markdown file or web page that Claude writes for you takes the same route.

**The API did not convert it.** Developers reported raw tags in answer text [in September 2025](https://github.com/anthropics/anthropic-sdk-python/issues/1031) and [in July 2026](https://github.com/anthropics/anthropic-sdk-typescript/issues/1119), the second time with Claude Sonnet 5. On December 10, 2026, an Anthropic engineer wrote there that it "should be fixed now". An earlier fix in September 2025 was followed by [a new report in November](https://github.com/anthropics/anthropic-sdk-python/issues/1060), so keep a check in place.

**The chat itself shows it.** People have posted about it [on Reddit](https://www.reddit.com/r/ClaudeAI/comments/1vz8r2p/this_week_claude_is_writing_out_cite_index/), more than once. We found no explanation from Anthropic for those cases. Ask Claude to repeat the answer with each source as a normal link, then open the links: a repeated answer is new text, and it can name a different page.

<h2 id="hidden">Where the tags hide</h2>

Most leaked citation codes are easy to spot. This one is not, because HTML has a real [`cite` element](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/cite). It is meant for the title of a book or an article.

- **On a web page,** the browser reads the tag as formatting. Readers see the words, usually in italics, and no numbers.
- **On GitHub,** the tag is removed when a Markdown file is shown. We checked this with GitHub's own converter. The raw file still has it.
- **In a plain text editor, a chat app or an email,** you see the whole tag.

So a page can look clean and still be full of them. To check a published page, count them in its HTML:

```bash
curl -s https://example.com/your-page | grep -oiE '<([a-z]+:)?cite( [^>]*)? index=' | wc -l
```

To check a folder of drafts:

```bash
grep -rniE '<([a-z]+:)?cite( [^>]*)? index=' --include='*.md' --include='*.html' .
```

Searching for `<cite` alone would also find titles that somebody marked up on purpose.

<h2 id="what-we-found">What we found in public files</h2>

On January 2, 2027, we used GitHub's search to collect 1,146 Markdown, text and HTML files that mention these tags. We read 1,084 of them, at most ten from any one repository. We left out prompts, tests and documentation by file name, copies of the same file, and files that had no complete tag with numbers outside a code sample. That left 721 files from 488 repositories: research notes, project plans, study notes and blog posts, with 9,794 tags.

| What we counted | Result |
| --- | --- |
| Files with no `http://` or `https://` address anywhere | 365 of 721 |
| Tags on a line that also has a web address | 217 of 9,794 |
| Published pages with the tags in their HTML | 33 |

**Half of the files have no full web address.** The tags show that Claude had a source for each passage. Some of these files name a source in words, but there is no link to follow.

**The 33 pages were live.** We took the 57 HTML files in the sample, worked out where GitHub Pages would publish each one, and opened it. 33 pages on 21 sites loaded with the tags in the code. Most of the others did not exist at that address.

The files are ones that people chose to put on GitHub, and six repositories hold 18% of the tags. Read the counts as examples, not as a rate for Claude.

<h2 id="find-the-source">Find the source again</h2>

1. **Open the conversation the text came from.** Find the same sentence. If the chat shows a source next to it, open that page.
2. **No source shown? Count the search results.** Open the list of results under the search step. For `index="10-1"`, try the tenth one. If Claude searched more than once, keep counting into the next list. This is our reading of the format, so let the page decide, not the number.
3. **Conversation gone?** The numbers cannot help you. Search for the most specific detail in the sentence, such as a figure or a name.
4. **Read the page.** The tag shows that Claude connected the words to a source. It does not show that the source says the same thing. The [fact-check skill](/blog/claude-fact-check-skill) does this comparison for a whole draft once the links are in.

Do not ask a new chat what `10-1` was. It has no access to that list and can only guess.

<h2 id="remove">Remove the tags</h2>

**One draft:** paste it into [the checker at the top of this page](#checker-heading). It removes the tags, keeps the words, and puts `[NEEDS SOURCE]` after each passage. Turn that off if you have already added the links. Your text stays in your browser.

**A file, or many:** this command does the same. It writes a new file and leaves the old one alone:

```bash
perl -0pe 's{<(?:\w+:)?cite\s(?:[^<>]*\s)?index=[^<>]*>((?:(?!</?(?:\w+:)?cite\b).)*)</(?:\w+:)?cite>}{$1 [NEEDS SOURCE]}gis' draft.md > draft.clean.md
```

Take out ` [NEEDS SOURCE]` to remove the tags without a mark. The command does not touch a normal `<cite>` around a title. It also changes tags inside code samples, which the checker leaves alone.

A tag that is never closed, or that has another one inside it, stays in the file. Run the `grep` command above once more on the new file, and fix what is left by hand.

Then search for `[NEEDS SOURCE]` and replace each one with a link, or cut the sentence.

<h2 id="api">If you call the API</h2>

For answer text, you should not need the tags. Read the `citations` list on each text block. For a [web search](https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool) it holds the page's address, its title and the cited text.

Tags in tool input are different, because nothing converts them. But you still have the search results, so you can turn the tags into links yourself, before the text is saved or sent:

```python
import re

# The words may not hold another cite tag, so an unclosed tag is left alone.
TAG = re.compile(r"<(?:\w+:)?cite\s(?:[^<>]*\s)?index=([^<>]*)>"
                 r"((?:(?!</?(?:\w+:)?cite\b).)*)</(?:\w+:)?cite>", re.S | re.I)


def search_results(messages):
    """Every web search result in the conversation, in order."""
    found = []
    for message in messages:
        blocks = message["content"] if isinstance(message["content"], list) else []
        for block in blocks:
            # A failed search holds an error here, not a list.
            if block["type"] == "web_search_tool_result" and isinstance(block["content"], list):
                found += block["content"]
    return found


def link_cites(text, results):
    """Replace each tag with its words and links to the results it names."""
    def swap(match):
        links = []
        for number in dict.fromkeys(re.findall(r"(\d+)-\d+", match[1])):
            if 1 <= int(number) <= len(results):
                page = results[int(number) - 1]
                title = re.sub(r"[\[\]]", "", page["title"] or page["url"])
                links.append(f"[{title}](<{page['url']}>)")
        return f"{match[2]} ({', '.join(links) or 'NEEDS SOURCE'})"

    return TAG.sub(swap, text)
```

Call `link_cites(text, search_results(messages))`, where `messages` is the whole conversation as plain dictionaries, with Claude's latest response as the last message.

We tested this on made-up responses in the documented shape, not on the live API. It assumes that the numbers count web search results only. If your request also includes documents, fetched pages or code execution, compare a few links with the text before you rely on it. Unclosed tags stay in the text, and tags inside code samples are changed like any other.

<h2 id="prevent">Keep them out of files</h2>

Add this to your project instructions, or to `CLAUDE.md` if you use Claude Code:

```text
When you write a file, do not use cite tags. They do not work in files.
Put a normal Markdown link to the page right after each claim that came
from a source. If you no longer have the address, write [NEEDS SOURCE].
```

It is a request, and we have not measured how often Claude follows it. So put the search in your publishing step as well. `grep` exits with `1` only when it read the file and found nothing, so this stops in every other case. It reads one line at a time and looks for the usual form of the tag:

```bash
grep -niE '<([a-z]+:)?cite( [^>]*)? index=' draft.md
if [ $? -ne 1 ]; then
  echo "Claude cite tags found, or the draft could not be read"
  exit 1
fi
```

Other tools leave other codes, such as `oaicite` and `turn0search0` from ChatGPT or `[cite_start]` from Gemini. Our guide to [AI citation codes](/blog/ai-citation-markers) explains each one and has a search that finds them all.

<h2 id="where-citeguild-fits">If the source is lost for good</h2>

For a fact, go to the original: the official page, the dataset, the paper. For a claim about how something works in practice, an article by someone who has done it is often the better source.

CiteGuild is a free index of such articles, published by its members. Claude can [search it while it writes](/blog/claude-code-blog-sources), and each result comes with the article's real address. It is not web search, it cannot tell you what `10-1` was, and you still have to read the article. Membership is in early access through [the waitlist](/waitlist).

<h2 id="questions">Questions</h2>

### What does cite index mean in a Claude answer?

It is the mark Claude puts around words that come from a source. In index="10-1", 10 is the number of the search result and 1 is the number of the sentence in it. The app is supposed to turn the mark into a source link before you see it.

### Is cite index a bug?

Seeing the tag is. Claude is told to write it, and the software around Claude should replace it. Anthropic said on December 10, 2026 that its API now does this for answer text. Tags inside files and other tool output were still being reported on January 1, 2027.

### Can I delete the tags?

Yes. Delete the opening and closing tag and keep the words between them. But each tag marks a claim that had a source, and the source is not in the tag. Find it first, or mark the sentence so that someone checks it.

### Why can't I see the tags on my page?

HTML has a cite element, so a browser treats the tag as formatting and shows only the words, usually in italics. GitHub drops the tag. Look at the source of the page instead.

### Which source is cite index 1-1?

Sentence 1 of the first search result or document that Claude was given. The number only means something inside that conversation, so you need the conversation to find the page.
