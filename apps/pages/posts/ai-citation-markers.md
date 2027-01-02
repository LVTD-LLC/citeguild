---
title: "oaicite, turn0search0, chatgpt-content-reference, [cite_start]: What AI Citation Codes Mean"
description: "What codes like chatgpt-content-reference, oaicite and turn0search0 mean, which still hold a link, and how to get the source back before you publish."
published_at: "2026-12-24"
updated_at: "2027-01-02"
author: "CiteGuild"
keywords: ["chatgpt-content-reference", "chatgpt://url-citation", "oaicite meaning", "contentReference oaicite", "turn0search0", "cite_start gemini", "utm_source=chatgpt.com", "codex-file-citation"]
topics: ["AI writing agents", "citation verification", "editorial workflows"]
related: [stop-ai-inventing-citations, gemini-grounding-api-redirect-links, codex-file-citation]
tool: "citation-checker"
howto_steps:
  - name: "Find every code before you delete any"
    text: "Run the checker on this page or the grep command on the draft, and list the sentence next to each code."
  - name: "Keep the links that survived"
    text: "An oai_citation code and a utm_source=chatgpt.com link still hold the full address. Open the page, then keep the link without the tracking parameter."
  - name: "Get lost sources from the original answer"
    text: "Reopen the conversation, or read the citation data in the API response, and copy the real address of the page behind each code."
  - name: "Check the page supports the sentence"
    text: "Open each recovered page and find the passage that backs the sentence. Narrow or remove the sentence if there is none."
  - name: "Block codes from publishing"
    text: "Add the search to your publishing step so that a draft with a leftover code cannot go live."
faqs:
  - question: 'What does :chatgpt-content-reference{index="0"} mean?'
    answer: "It is the code ChatGPT has been leaving in copied answers since about September 2026. The index is a position in the list of references behind that answer, counted from 0. The code usually stands where a source button was, and it does not contain the address of the source."
  - question: "What is chatgpt://url-citation?citation-number=0?"
    answer: "It is an address that only means something inside ChatGPT. The number seems to be the position of a source in that answer, so the link opens nothing useful anywhere else. Go back to the conversation to find the real page."
  - question: "What does oaicite mean?"
    answer: "It is a placeholder ChatGPT uses for a source link. In :contentReference[oaicite:0]{index=0}, the number seems to count the sources in that answer. The code does not contain the address of the source."
  - question: "What does turn0search0 mean?"
    answer: "It is a source ID from OpenAI's citation format. turn0 is the first tool call in that response, and search0 is one of the search results it returned. The ID means nothing outside that response, so it cannot be looked up later."
  - question: "What is [cite_start] in Gemini text?"
    answer: "It marks where a cited passage begins. The matching [cite: 1] at the end holds the source number from that Gemini answer. Neither one holds a link."
  - question: "Can I just delete the codes?"
    answer: "Deleting them fixes how the text looks, but the sentence is then an unsourced claim. Recover the source, find a new one, or narrow the claim first."
  - question: "Should I remove utm_source=chatgpt.com from links?"
    answer: "Yes. The link works without it. The parameter is a tracking label, so leaving it in tells the linked site that your readers came from ChatGPT."
---

*The code formats were checked on December 24, 2026, against the vendor documentation, source code and public reports linked below. The newer ChatGPT codes were added on December 29, 2026. Gemini's temporary links were added on December 31, 2026, and the bracketed Codex form and Grok's render tags on January 1, 2027. Claude's row was corrected on January 2, 2027. We did not reproduce each leak in each product.*

You paste an AI answer into a draft and find `:chatgpt-content-reference{index="0"}` at the end of a sentence. Or `:contentReference[oaicite:0]{index=0}`, `citeturn0search0` or `[cite_start]`. Each one is a citation that was meant to appear as a link and did not.

It is tempting to delete the codes and move on. But a code marks a sentence that had a source, and most codes do not say what that source was. Once you delete it, nothing shows that the sentence needs checking. So find the source first, then remove the code.

On this page: [what each code means](#what-each-code-means), [the newer ChatGPT codes](#chatgpt-content-reference), [Grok's render tags](#grok-render), [why they appear](#why-they-appear), [get the source back](#get-the-source-back), [if you call an API](#api), [stop them reaching your site](#block-them), and [questions](#questions).

<h2 id="what-each-code-means">What each code means</h2>

The last column matters most. It tells you whether you can still get to the source from the text alone.

| What you see | Where it comes from | What it still tells you |
| --- | --- | --- |
| `:chatgpt-content-reference{index="0"}` | ChatGPT, since about September 2026 | A position in that answer's list of references. No link. |
| `chatgpt://url-citation?citation-number=0` | ChatGPT | A number that seems to count that answer's sources. No link you can use. |
| `chatgpt://generic-entity?number=0` | ChatGPT | Nothing about a source. It sits on a name, such as a company or a place. |
| `:contentReference[oaicite:0]{index=0}` | ChatGPT | A number that seems to count that answer's sources. No link. |
| `[oai_citation:0‡example.org](https://example.org/page)` | ChatGPT | **The full link.** |
| `citeturn0search0`, `turn1view0`, `fileciteturn0file2` | ChatGPT and OpenAI's API | Which tool call and which result. No link. |
| `Wikipedia+1`, `ISO+3ISO+3` | ChatGPT | The publisher's name, but not the page. |
| `({"attribution":{"attributableIndex":"1009-1"}})` | ChatGPT | A number pair. No link. |
| `【4:0†source】` | OpenAI's file search | A position in that run's file results. No file name. |
| `【6†L9-L11】` | OpenAI's open-weight models, and reported from DeepSeek | Line numbers on a page the model opened. No link. |
| `:codex-file-citation{path="/tmp/report.xlsx"}` | Codex and ChatGPT | Usually a file path on the computer where Codex ran. Sometimes a web address. [How to replace it](/blog/codex-file-citation). |
| `【F:src/app.py†L2-L9】` | Codex in 2025 | A file in the project and its line numbers. |
| `[cite_start]`, `[cite: 1, 2]`, `[span_1](start_span)` | Gemini | Source numbers from that answer. No link. |
| `vertexaisearch.cloud.google.com/grounding-api-redirect/…` | Gemini's API and tools built on it | A Google link that forwards to the page, [for a limited time](/blog/gemini-grounding-api-redirect-links). |
| `<grok:render card_id="…" type="render_inline_citation">` | Grok | Reported to be a position in that answer's search results, in `citation_id`. No link. [More below](#grok-render). |
| `<grok-card data-id="…">`, `grok_render_citation_card_json` | Grok | An internal card ID. No link. |
| `[web:1]`, `[attached_file:1]` | Reported from Perplexity | A source number from that answer. No link. |
| `<cite index="1-1">…</cite>` | Claude | Which words had a source, and its number in that conversation's search results. No link. [How to read and remove it](/blog/claude-cite-index). |
| `utm_source=chatgpt.com` or `utm_source=openai` in a link | ChatGPT | **The full link**, plus a tracking label. |

Most of the older ChatGPT, Gemini, Grok and Perplexity shapes come from Wikipedia's [list of AI markup errors](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing/Markup), where editors collect real examples from articles and drafts. The tracking labels are on its [main page about signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing). We found no official explanation of the `oaicite` number. Three codes have a first-party source:

- **`turn0search0`** is described in OpenAI's [citation formatting guide](https://developers.openai.com/api/docs/guides/citation-formatting). The number after `turn` goes up once per tool call, and the rest names the result.
- **`【6†L9-L11】`** is the citation format in the browser tool that OpenAI documents for its [gpt-oss models](https://developers.openai.com/cookbook/articles/openai-harmony). Wikipedia's page links this shape to DeepSeek, so do not use it alone to decide which tool wrote a text.
- **`:codex-file-citation`** is handled in [Codex's own source code](https://github.com/openai/codex/blob/main/codex-rs/tui/src/markdown_render/inline_directives.rs), which turns it into a file link. Outside Codex it stays as plain text. We have [a guide to this one](/blog/codex-file-citation), with a script that turns it into a link.

The `【4:0†source】` shape shows up in developers' [file search responses](https://community.openai.com/t/when-searching-in-the-assistant-the-file-references-seems-to-be-wrong/515157), where the file it refers to is listed separately. For `[cite_start]` we have only user reports, such as [this one from December 2026](https://github.com/zexadev/gemini-web2api-go/issues/125), which says Gemini's web app hides the code or shows a source button.

<h2 id="chatgpt-content-reference">The newer ChatGPT codes</h2>

### :chatgpt-content-reference{index="0"}

This one does the job `oaicite` used to do. The earliest dated example we found is [a GitHub issue from September 21, 2026](https://github.com/Fristy89/Bandly/issues/1). We found no explanation from OpenAI. The clearest account is in the [source code of Chat on Steroids](https://github.com/totec448-spec/chat-on-steroids/blob/47c29cc48fb752178202ca11e8314dd3c19aadab/src/shared/session.ts), an independent browser extension that reads ChatGPT's page: the index is a position in the answer's list of references, and one position can hold several sources. That is the "+2" you see on some source buttons.

It can come from ChatGPT's own Copy button. [Oracle](https://github.com/steipete/oracle/blob/f6168bc44b3d9982ee50b2217ab98454282b9310/src/browser/actions/assistantResponse.ts), an open-source tool that presses that button for you, has a step that removes the code from some of the copied answers.

To see what is left once the code is in a file, we searched public GitHub repositories on December 29, 2026 and read 470 Markdown and text files that contain it, from more than 200 repositories:

- **270 of the 470 files had no web address anywhere.** Whatever pages those answers used, the files no longer link to them.
- **About 5,000 of 5,200 codes sat on a line without a web address.** We counted repeated lines once.
- **More than 130 codes stood right before a link to a file ChatGPT had made,** such as `[report.html](sandbox:/mnt/data/report.html)`. There the code marks the file, not a source.

We read about the first 500 of 1,200 matching files, and a few large repositories supplied many of the codes. Read these as examples, not as a rate for all ChatGPT answers. Some files only mention the code instead of having leaked it.

**With two colons and a line of its own,** as in `::chatgpt-content-reference{index="1" source_message_id="…"}`, the code can stand for a whole reply. In [a bug report for the Codex app](https://github.com/openai/codex/issues/50329), all five replies the app read from one ChatGPT conversation came back as nothing but this line. You are then missing the text as well as the source, so copy the answer again from the conversation.

### chatgpt://url-citation and chatgpt://generic-entity

These are link addresses that only ChatGPT understands. They look alike, but only one is about a source:

- `chatgpt://generic-entity?number=0` sits on a name, as in `[Microsoft](chatgpt://generic-entity?number=0)`. We read 90 public files with these links, and the link text was a name or a term: a company, a product, a place, a person, a concept. Keep the words and remove the link. `chatgpt://product-detail?product-number=0` does the same for a product.
- `chatgpt://url-citation?citation-number=0` is, by its name, a citation. People search for it, but we found no public page that shows one in context, so this reading is our inference. Treat the sentence as one that lost its source.

The checker above handles both kinds of link: it keeps the words, removes the address, and marks a sentence only when a citation is missing. An address that is not part of a Markdown link may be left for you to look at.

<h2 id="grok-render">Grok's render tags</h2>

A Grok answer can come out with a block like this after a sentence:

```xml
<grok:render card_id="07c2c1" card_type="citation_card" type="render_inline_citation">
<argument name="citation_id">0</argument>
</grok:render>
```

The app is meant to draw a source button there. `card_id` is an internal label and says nothing about the source. `citation_id` is the useful part. [One developer's record of a Grok answer](https://onlyfanout.com/blog/grok-citations) found that it is a position in the full list of results from that answer's searches, counted from 0. The same page can have several numbers. We found no explanation from xAI, and the number is no help without the original conversation.

Look at `type` before you treat a tag as a lost source:

| `type` | What stood there |
| --- | --- |
| `render_inline_citation` | A source button. Find the source again. |
| `render_searched_image` | An image Grok found on the web. |
| `render_generated_image`, `render_edited_image` | An image Grok made. |
| `render_file` | A file Grok made, with its path on the computer Grok worked on. |

On January 1, 2027, we read 129 public files with these tags, from 59 repositories. About nine in ten of the 3,436 tags were citations, and 51 of the 129 files had no web address anywhere. We collected about 960 matching files from GitHub's search and read 395, at most ten per repository. The 129 are what remained without prompts, documentation and files that had no complete tag. One repository supplied 39% of the tags, so read the counts as examples, not as a rate for Grok.

<h2 id="why-they-appear">Why the codes appear</h2>

The model writes a short code, and the app is supposed to swap it for a link before you see it. The code leaks when that swap does not happen. There are three common ways:

- **Copy and paste.** The app shows a neat source button, but the copied text carries the code. Wikipedia's editors describe this for `turn0search0`. OpenAI's format wraps it in invisible characters, which is why it can look like one run-together word.
- **Structured or raw output.** If you ask for JSON or a file, the answer may skip the step that draws links. One ChatGPT user [reported `oaicite` codes](https://community.openai.com/t/contentreference-oaicite-0-index-0-bug/1084445) in web search answers returned as JSON.
- **An API that did not convert it.** Developers have reported raw `filecite` codes [from OpenAI's file search](https://community.openai.com/t/unexpected-citation-markers-appearing-in-text-output-when-using-file-search/1362380) and raw `<cite index>` tags [from Claude's API](https://github.com/anthropics/anthropic-sdk-typescript/issues/1119). Claude also leaves these tags in files it writes, where a browser hides them. We have [a guide to those](/blog/claude-cite-index).

<h2 id="get-the-source-back">Get the source back</h2>

Work through the draft one sentence at a time.

**If the code still holds a link,** open it. Check that the page says what your sentence says, then keep the link and drop `utm_source=chatgpt.com`.

**If the link starts with `vertexaisearch.cloud.google.com`,** open it today and copy the address of the page it leads to. These links stop working, and [the address does not say where they went](/blog/gemini-grounding-api-redirect-links).

**If the code only holds a number,** go back to the answer it came from. Open the original conversation, find the same sentence, and open the source shown next to it. Go by the sentence, not by the number: an answer's references can include files and images, so `index="3"` need not be its fourth source. Copy the address from your browser, not from the chat.

**If the conversation is gone,** the code cannot help you. `turn0search0` only means "a search result from the first tool call" in that one response. Asking a new chat what it pointed to will get you a guess. Treat the sentence as a new claim: search for it, or cut it.

**If the code names a file,** find out where the file came from. A path on someone's laptop or `【4:0†source】` is no use to a reader. Link the public version of that document, or say in the text that the figure comes from your own data.

Then read the page. A code shows that the tool attached a source, not that the source agrees with the sentence. The [source-selection guide](/blog/find-sources-ai-writing#check-support) covers how to judge that. If no page supports the sentence, narrow it or remove it.

<h2 id="api">If you call an API</h2>

Do not strip the codes from the text and throw them away. The real source is often in the same response, next to the text:

- **OpenAI:** read the `annotations` on the output text. [File search](https://developers.openai.com/api/docs/guides/tools-file-search) returns a `file_citation` with the file name. If you use the `turn0…` format in your own prompts, the citation guide above includes parsing code.
- **Gemini:** [search grounding](https://ai.google.dev/gemini-api/docs/google-search) returns `url_citation` annotations with start and end positions in the text. The older Generate Content API uses `groundingMetadata` instead.
- **Claude:** the [citations feature](https://platform.claude.com/docs/en/build-with-claude/citations) returns `cited_text` and the location in the document you sent.

Turn those into ordinary links while you still have the response. After that, only the code is left.

<h2 id="block-them">Stop them reaching your site</h2>

Asking for "full links in Markdown, no citation codes" can help, but it is only a request. Add a check that looks at the finished text. This one works with GNU grep and prints each line that holds a code from the table, except the `Wikipedia+1` labels, which look too much like normal writing:

```bash
grep -nE 'chatgpt-content-reference|chatgpt://(url-citation|generic-entity|product-details?)\?|contentReference\[oaicite|oai_citation:|turn[0-9]+[a-z]+[0-9]+|attributableIndex|【[0-9]+(:[0-9]+)?†|【F:[^】]+†|codex-file-citation|\[cite(_start|_end|:)|\((start|end)_span\)|<grok:render|grok-card|grok_render_citation|\[(web|attached_file):[0-9]+\]|<([a-z]+:)?cite( [^>]*)? index=|vertexaisearch\.cloud\.google\.com.{1,3}grounding-api-redirect|utm_source=(chatgpt\.com|openai)' draft.md
```

`grep` exits with status `0` when it finds a code, `1` when it finds none, and `2` when it cannot read the file. In a publishing script, continue only on `1`. Put these lines right after the command:

```bash
status=$?
if [ "$status" -ne 1 ]; then
  echo "Citation codes found, or the draft could not be read"
  exit 1
fi
```

The check only catches codes. A draft with none can still link to a page that does not exist or does not support the sentence. For that, use a [check that opens each cited page](/blog/stop-ai-inventing-citations#pre-publish-check) and compares it with a quoted passage.

If you write with an agent, have it save each address when it opens the page, not when it writes the paragraph. The codes then stop mattering, because the list of real sources sits outside the draft. The same guide shows [how to keep that list](/blog/stop-ai-inventing-citations#record-sources).

<h2 id="where-citeguild-fits">When you need a new source</h2>

Some sources will not come back. For facts, go to the original: the official document, the dataset, the paper. For claims about how something works in practice, an article by someone who did it is often the better source.

CiteGuild helps with that second kind. It is a free index of articles published by its members, and writing agents [search it over MCP or an API](/blog/find-sources-ai-writing#search-with-mcp). Results come with the article's real address. It is not web search, it will not know what `turn0search0` pointed to, and you still have to read the article. Membership is in early access through [the waitlist](/waitlist).

<h2 id="questions">Questions</h2>

### What does :chatgpt-content-reference{index="0"} mean?

It is the code ChatGPT has been leaving in copied answers since about September 2026. The index is a position in the list of references behind that answer, counted from 0. The code usually stands where a source button was, and it does not contain the address of the source.

### What is chatgpt://url-citation?citation-number=0?

It is an address that only means something inside ChatGPT. The number seems to be the position of a source in that answer, so the link opens nothing useful anywhere else. Go back to the conversation to find the real page.

### What does oaicite mean?

It is a placeholder ChatGPT uses for a source link. In `:contentReference[oaicite:0]{index=0}`, the number seems to count the sources in that answer. The code does not contain the address of the source.

### What does turn0search0 mean?

It is a source ID from OpenAI's citation format. `turn0` is the first tool call in that response, and `search0` is one of the search results it returned. The ID means nothing outside that response, so it cannot be looked up later.

### What is [cite_start] in Gemini text?

It marks where a cited passage begins. The matching `[cite: 1]` at the end holds the source number from that Gemini answer. Neither one holds a link.

### Can I just delete the codes?

Deleting them fixes how the text looks, but the sentence is then an unsourced claim. Recover the source, find a new one, or narrow the claim first.

### Should I remove utm_source=chatgpt.com from links?

Yes. The link works without it. The parameter is a tracking label, so leaving it in tells the linked site that your readers came from ChatGPT.
