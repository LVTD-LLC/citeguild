## 2027-01-02

- Compare sites in a sortable dashboard table. Search by site or domain, filter by status or missing indexed pages, and choose which metrics to show. Column preferences stay in this browser.
- Publish a guide to the raw `<cite index="10-1">` tags that Claude leaves in text. Google suggests searches for them, and the citation-codes guide had only one table row. It explains the numbers, why the tags end up in files, and how to find the source, remove the tags or turn them into links from an API response. It shows that browsers and GitHub hide the tags: of 57 HTML files in public repositories, 33 were live pages that still had them on January 2, 2027. A count of 721 public files found no `http` address in 365. The draft checker is on the page too. Tests run the exact published commands and code.
- Fix the draft checker for Claude's tags. It missed tags with escaped or curly quotes, extra attributes, or no closing tag. In the 721 files, 20 still had a tag after a repair before this change and 13 after it, mostly code samples and stray closing tags. The published `grep` command in the citation-codes guide finds tags with extra attributes too.

## 2027-01-01

- Explain Grok's `<grok:render>` tags in the citation-codes guide, its checker and its published `grep` command. The guide covered two rarer Grok codes and missed this one. The checker marks a sentence as missing its source only for a citation tag and leaves tags for images and files in place.
- Publish a guide to `codex-file-citation`, the code Codex and ChatGPT leave where a file link should be. People already found two other guides by searching for it, but neither explained it in full. It shows how to read the code, which Codex versions draw it as a link, and how to replace it. A standard-library `codex_links.py` turns a code into a relative link when the file is in the project, into a web link when it holds an address, and into a plain file name otherwise, which also removes the user name in the path. It makes no requests and changes a file only with `--write`. A count made on January 1, 2027 read 404 public files with leftover codes: 230 showed a user's home folder. Tests run the exact published script. The citation-codes guide, its checker and its published `grep` command now also find the older `【F:path†L1-L2】` form. The checker keeps the GitHub address in the older form with `git_url`, and no longer asks for a source when the code names a file that Codex made.

## 2026-12-31

- Stop offering a command line tool in the citation-codes guide. It was removed on December 24; members search over MCP or the API.
- Fix which address the published citation check script opens. It removed the slash at the end of an address, so a good link to a site that needs the slash was reported as dead, and it could not open an address with a non-ASCII letter. It now opens the address as the draft has it. The fact-check skill's `save_pages.py` had the same fault and takes the address from the same function. Tests run both scripts against pages that exist only at those exact addresses.
- Publish a guide to the `vertexaisearch.cloud.google.com/grounding-api-redirect` links that Gemini returns as sources. It explains that they are temporary, quotes the lifetime and the rule against automated access from Google's documentation, and shows how to replace each link by hand. A standard-library `grounding_links.py` lists the links in a draft with the publisher, the sentence and a search to try. It makes no requests. A survey made on December 31, 2026 read 393 public files: 6,172 of the 7,221 different links were in files unchanged for more than 30 days. The citation-codes guide, its checker and its published `grep` command now find these links too; the checker leaves them in place because they may still open. Tests run the exact published script. Link the guide from the citation-codes, archiving and invented-citations guides and `/llms.txt`.

## 2026-12-30

- Publish a guide with a free Claude skill that fact-checks a draft against the pages it links to. The skill saves the full text of each cited page, compares every linked claim with it, and uses the citation check script from the invented-citations guide to prove that each supporting quote is on the live page. It can be downloaded at `/blog/claude-fact-check-skill/fact-check-draft.zip`. The guide reports our test on December 30, 2026: five runs each on two drafts with 24 planted errors, where a plain prompt found every error too, but accepted a true claim from a long page only with a warning. The download takes the check script from that guide, so there is one copy. Tests keep the page and the download identical and run both scripts from the download. Link it from the invented-citations and Claude Code guides and `/llms.txt`.

## 2026-12-29

- Explain ChatGPT's newer citation codes in the citation-codes guide: `:chatgpt-content-reference{index="0"}`, `chatgpt://url-citation?citation-number=0` and `chatgpt://generic-entity?number=0`. People already reached the guide by searching for them, but it did not mention them. A new section says what each one stands for, which are not sources at all, and what was left in 470 public files that contain the first code, read on December 29, 2026: 270 had no web address anywhere. The checker on the page and the published `grep` command find the new codes. The checker keeps the words of a `chatgpt://` link, removes the address, and asks for a source only when a citation is missing.

## 2026-12-28

- Fix the citation check script in the invented-citations guide. It ignored punctuation when it looked for a quoted passage, so $29 passed on a page that says €29, "-5%" as "+5%" and `!=` as `=`. Symbols now have to match, a claim fails when its passage gives the number with another currency sign, and reference-style links are checked instead of skipped. A draft with evidence rows but no readable links no longer passes. More passages copied from a Markdown version of a page match: of 998 sentences sampled that way from 86 pages our guides cite, the old script found 895 and the new one 974. The archive check script accepts Markdown passages too. The guide says what changed for readers who copied the first version. Tests run both published scripts on the same cases.

## 2026-12-27

- Publish a guide to robots.txt for AI crawlers. It separates the crawlers that find pages to cite from the ones that collect training data, explains the shared `__usage_ai-training` opt-out announced on October 30, 2026 and the Google-Extended trade-off, and includes a file to copy and a standard-library `ai_access.py` checker. A survey made on December 27, 2026 read 5,586 usable robots.txt files from the 10,000 most popular domains: of the 854 that close `GPTBot` by name, 351 also close at least one AI search crawler on the home page. Tests run the exact published script and the recommended file. Link it from the research-methods and publication-date guides and `/llms.txt`.
- Publish a guide to archiving the sources an article cites. A standard-library `archive_check.py` finds the newest Wayback Machine copy of each cited page and checks that it contains the cited passage, reading the same `evidence.json` as the citation check. The guide has an archive rule for agents, steps for repairing a dead citation, and a survey of 91 pages our guides link to, made on December 27, 2026: 83 had an archived copy, and on 19 of the 77 we could compare, the newest copy lacked at least one sentence sampled from the live page. Tests run the exact published script. Link it from the citation-check, outbound-links and publication-date guides and `/llms.txt`.

## 2026-12-26

- Stop link suggestions that no editor would use. Privacy, terms, contact and sign-in pages are no longer suggested, from or to. Edited copies, such as the same help page on two sites, are recognised by the sentences they share and skipped. A sentence printed on both pages is never quoted as the place for a link. Before this, two members' matching privacy policies ranked among the strongest network suggestions. Pages are recognised by common English, German, French and Spanish paths. Articles are compared again after the release, 200 per half hour; approved, dismissed and linked suggestions are kept.

## 2026-12-25

- Publish a guide to finding internal linking opportunities with an AI agent. A standard-library `link_worklist.py` reads a sitemap, lists the pages that few other pages link to in their text, and can save each page's text for an agent to search. The guide has an agent rule for proposing links by reading, and reports what we found on our own blogs on December 25, 2026: 32 of 194 posts had no link in text from another post, an AI agent asked to judge like a careful editor approved 6 of 26 links picked by title-word matching, and an agent that read the pages proposed links for 13 of 24 neglected pages. Tests run the exact published script. Link it from the home page, the SaaS publisher page, the outbound-links and research-methods guides, the footer and `/llms.txt`.
- Describe link suggestions on the home page, the membership page and in `/llms.txt`. The feature shipped on December 24 but no public page mentioned it.

## 2026-12-24

- Add the MIT license at the repository root and document self-hosting for a private portfolio.
- Remove the Go CLI. MCP is the interface for AI agents and the REST API covers everything else, so the `cli/` source, its release workflow, the CI job, the Makefile targets and the member CLI docs page are gone. The home page, membership page, dashboard, settings, `/llms.txt` and the guides no longer point to the `citeguild` command: the OpenClaw and Hermes guides drop their "CLI alternative" sections, the source-selection guide drops its shell walkthrough, and the citation-check guide appends search results with curl instead. Already installed binaries keep working against the API but get no updates.
- Raise the link suggestion relevance cutoff from 0.5 to 0.6. Matches near 0.5 were often two pages that only shared a broad subject. Open suggestions below the cutoff are removed on the next scan, within 30 minutes; approved, dismissed and linked ones are kept.
- Stop link suggestions quoting an article's own headline as the passage where a link would fit. Extracted text often starts with the title, so the passage is now always a sentence from the body.
- Add link suggestions for articles that are already published. Each site has a **Suggestions** tab with two lists: related pages on the same site, and related articles on other member sites, that the article does not link to yet. A suggestion shows your article, the sentence about the other page's subject, the other page and a sentence from it. Approve, dismiss or reopen each one; dismissed pairs are not suggested again, and a suggestion moves to **Linked** once a later sync finds the link. CiteGuild never edits a site or proposes anchor text, and only the owner of the linking article sees a suggestion. Matching reuses stored article vectors, so scans make no embedding or model calls. Articles are compared every week and after their text changes, 200 per half hour. The same list and decisions are available at `GET /api/v1/link-suggestions`, `POST /api/v1/link-suggestions/{id}/decision` and the MCP tools `list_link_suggestions` and `decide_link_suggestion`. Turn scanning off with `CITEGUILD_LINK_SUGGESTIONS_ENABLED=False`; tune matches with `CITEGUILD_LINK_SUGGESTION_MIN_RELEVANCE`.
- Publish a guide to the citation codes AI tools leave in text, such as `oaicite`, `turn0search0` and `[cite_start]`. A table shows what each code means and whether it still holds a link, followed by how to recover the source and a `grep` check for publishing scripts. A checker at the top of the page lists every sentence that lost its source, keeps links that survived and marks the rest `[NEEDS SOURCE]`. It runs in the browser and sends nothing. Posts can now show a tool above their text through a `tool` front matter field. Link the guide from the invented-citations, outbound-links and Codex guides, the footer and `/llms.txt`.
- Show the tick in the "I have saved my recovery codes" checkbox in light mode. The tick was white on a near-white box.

## 2026-12-23

- Publish a guide to adding real sources to an n8n blog writing workflow. It searches CiteGuild once per claim with n8n's MCP Client node, then stops the run when the draft links to a page no search returned. The guide has an importable workflow at `/blog/n8n-blog-writing-sources/workflow.json`, compares the MCP Client and MCP Client Tool nodes, and shows how to catch an AI Agent that never searched. Tested on n8n 2.50.18 on December 23, 2026. Link it from the source-selection guide, the citation-check guide, the footer, the guide index description and `/llms.txt`.
- Stop public pages scrolling sideways by a few pixels on phones. The registration ticks on section rules stick out past the page frame, so the public page shell now clips horizontal overflow. The sticky header is unaffected.
- Let search engines show full snippets and large image previews for guides. Guides used a shorter robots default than every other public page; both now use the same value.
- Update sqlparse from 0.6.0 to 0.6.1 to clear CVE-2026-112307, which blocked the dependency security check.

## 2026-12-22

- Make guides, member docs, the privacy policy and the terms readable in dark mode. The typography plugin's light-only text colors overrode the site palette in `.app-prose`, so body text and headings were dark on a dark page. List the publication-date guide in `/llms.txt`.
- Remove the unused Pillow dependency. CVE-2026-137940 affects the newest release and has no fixed version, which blocked the dependency security check. Nothing in the app, its migrations or its other packages imports Pillow.
- Publish a guide to finding a web page's publication date. It explains which labelled dates to trust, which date a citation needs, and what to record when a page gives none. It includes a standard-library `page_dates.py` that lists every date a page gives for itself with its source and tests the published date against the first Wayback Machine copy, and a source-date rule for `AGENTS.md`. It reports a survey of the 64 external pages our guides link to, made with the same script on December 22, 2026: 13 of the 62 readable pages had a labelled published date. Tests run the exact published script. Link it from the source-selection guide and the citation-check guide.
- End every guide, and the guide index, with a **Join the waitlist** button instead of a link to the membership page, which only pointed on to the waitlist. Signed-in members see **Open dashboard**. Replace the same three links under every guide with three related guides, chosen per post through an optional `related` front matter list and filled from shared topics.
- Name waitlist requests in the privacy policy: the email address, the optional name, site and note, and that they are used to reply. Show the date the policy last changed, which the policy already promised.

## 2026-12-21

- Refresh the CiteGuild mark, favicons and link previews to match the editorial redesign. Download the media kit from the footer for logos, social posts, avatars and headers.
- Remove invitations. Signup no longer asks for an invitation code, members no longer have an invite link or code in Settings, and the `MemberInvitation` table is dropped. The waitlist is the only public way in; the owner replies to each request with the signup link, which works for anyone who opens it.
- Add a public waitlist at `/waitlist`: visitors leave an email and, optionally, a name, site, and a note, and the owner is notified so they can reply personally with the signup link. Public calls to action now lead to the waitlist; signup stays live by direct link. Requests are stored once per email, rate-limited per network, and listed in the Django admin.
- Redesign every page from scratch as an editorial index: warm paper, ink, a serif for headlines, a monospace for facts, one vermilion accent, and a highlighter mark for cited passages. Light and dark mode are now one palette swap in `frontend/src/styles/index.css`, so templates no longer carry `dark:` variants. Fonts (Instrument Serif, Geist, Geist Mono) are self-hosted from `frontend/static/fonts/`; no page requests a remote font or script. `DESIGN.md` is rewritten to match.
- Rebuild the home page around a single-column hero, a worked example of one source search shown as the real MCP, CLI, and REST calls, an ordered three-step explanation, separate paths for publishers and for people who write with agents, a plain list of what CiteGuild does not promise, featured guides, and visible questions and answers. Rework pricing into a membership page, and restyle the SaaS use-case page, guides, docs, legal pages, and the 404 page.
- Rebuild the signed-in product: the dashboard lists sites as responsive rows instead of a 72rem table and puts agent setup first, with a three-step empty state; site, article, link, settings, and admin screens share one header, tab, table, and form system. Sign-in, sign-up, passkey, verification, recovery, and MFA screens use a focused shell with visible labels.
- Prepare public pages for search engines and AI answer engines: shared title, description, canonical, Open Graph, and Twitter tags; FAQ markup that is generated from the visible answers; a footer that links the product, agent setup guides, and guides from every public page; `robots.txt` that names AI crawlers and keeps private routes out; and a new `/llms.txt` summary of the product, interfaces, and guides.
- Remove the third-party confetti script from the dashboard.

- Deploy the web server and worker through Kamal on prod-1 after CI passes. Keep database services private and preserve existing domain redirects and integration routes.

- Publish a guide to adding source search to a Hermes Agent writing workflow: put `CITEGUILD_API_KEY` in the profile's `.env` and reference it as `Bearer ${CITEGUILD_API_KEY}` in an `mcp_servers.citeguild` entry in `config.yaml`, limit it to `search_member_articles` and `get_user_info` with `tools.include` and turn off the prompt and resource utility tools, check it with `hermes mcp test`, put the source rule in the one context file Hermes loads for the project, and give cron jobs `--workdir` and the `mcp-citeguild` toolset. Tested against Hermes Agent v1.0.8 on December 21, 2026, including `hermes mcp add --auth header`, the missing-variable and rejected-key errors, and that Hermes strips a variable referenced in an MCP header from terminal commands; the OAuth route is labeled untested. Link it from the source-selection guide and the OpenClaw, Claude Code and Codex guides, and say there that Hermes works with either MCP or the CLI.

## 2026-12-20

- Publish a guide to adding source search to an OpenClaw writing agent: put `CITEGUILD_API_KEY` in the Gateway's environment (`~/.openclaw/.env`) and reference it as `Bearer ${CITEGUILD_API_KEY}` in an `mcp.servers.citeguild` entry, limit the server to `search_member_articles` and `get_user_info` with a tool filter, check it with `openclaw mcp doctor --probe` and `openclaw mcp probe --json`, add an `AGENTS.md` source rule, and run the search from scheduled jobs without an OAuth sign-in. Tested against OpenClaw 2026.12.8 on December 20, 2026, including that `openclaw mcp add` rejects an environment-referenced header during its pre-save check; the OAuth route is labeled untested. Compare the MCP route with the `citeguild` CLI. Link it from the source-selection guide and the Claude Code and Codex guides, and say there that OpenClaw works with either MCP or the CLI.

## 2026-12-19

- Publish a guide to restricting an AI agent's web search to trusted domains. It compares the domain filters in Claude's web search tool, OpenAI's Responses `web_search` tool, Perplexity's Search API, Tavily and Exa (parameter names, whether allow and block lists combine, subdomain and path matching, documented limits, checked December 19, 2026), and notes where Claude Code's WebFetch rules differ. Includes one `policy.json` format and a standard-library `check_source_policy.py` that prints the policy as each API's filter, warning about rules an API cannot express, and fails draft or retrieval-log links outside the allow list, inside the block list or on a non-ASCII hostname. It also documents CiteGuild's 20 exact `excluded_domains` and the absence of an allow list. Tests run the exact published script. Link it from the source-selection guide and the MCP source-server comparison.

## 2026-12-18

- Publish an RSS feed of the blog at `/blog/feed.xml` with the 20 newest indexable guides, each with its title, description, publication date, author and topics. Every URL in the feed comes from the configured site URL, never the request host. The blog index and every post advertise the feed with an autodiscovery link, and the blog index links to it so readers can follow new guides in a feed reader.

## 2026-12-17

- Explain what happens when a page leaves a member's sitemap on the SaaS publisher guide: nothing after one missed check, Inactive and out of search after two, recoverable for 30 days, then permanently deleted with its detected-link records. Add migration guidance and a matching FAQ answer, and point the Pages "Inactive" step and the URL-change step to it.

## 2026-12-16

- Purge pages and linked records after 30 days of confirmed sitemap removal. Recheck aliases and a recent completed inventory before deleting; retry failed vector cleanup without losing the database record.
- Retire pages and their incoming and outgoing network links in batches after two distinct sitemap omissions. Recover long crawls without restarting them, show current link counts, and protect returned pages from delayed search cleanup.
- Retry a member-article search once when the vector index times out or drops the connection, instead of returning `search_index_unavailable` on the first slow query. In production, a vector query that had to read from disk took 2–9 seconds against a 5-second client timeout, while the same query a moment later took milliseconds; over the previous 45 days, 42 of 134 MCP searches failed this way, mostly the first search after a quiet period. HTTP error responses and index contract failures are still not retried, and the retry is bounded to one extra attempt.

## 2026-12-15

- Publish an outbound link policy for AI writing agents: link only where a sentence needs support, cite the page that supports it rather than a homepage, write anchor text that names the destination, choose `rel` values by relationship (none for editorial citations, `sponsored` for paid or affiliate links, `ugc` for user links, `nofollow` only for untrusted pages) and avoid the link patterns in Google's spam policies. Includes a copyable agent policy block and a standard-library `check_links.py` that flags generic or URL anchor text, empty and chained links, homepage citations and tracking parameters in a Markdown draft, and reports the link count without treating it as a target. Tests run the exact published script. Link it from the source-selection guide and the citation-check guide.

## 2026-12-14

- Publish a guide to stopping AI writing agents from inventing citations: keep a `sources.json` of what the agent actually retrieved, write an evidence row with a copied passage for every link, add a no-source agent rule, and run a copyable standard-library `check_citations.py` that blocks links never retrieved, missing evidence rows, 404s, passages not on the live page and claim numbers the passage does not contain, while reporting pages it could not check as unchecked rather than passed. Tests run the exact published script against local pages. Link it from the review section of the source-selection guide.

## 2026-12-13

- Mark the hosted MCP tools `get_user_info` and `search_member_articles` as read-only with MCP tool annotations, so clients that honor them (Codex in its default `auto` approval mode) can run CiteGuild searches without a write-approval prompt, including in `codex exec`. Update the Codex guide's approval section and FAQ and the MCP docs to match.
- Patch the locked Django from 6.0.8 to 6.0.11 to clear nine newly published CVEs flagged by the dependency audit, without weakening the audit gate.

## 2026-12-12

- Tighten the Codex source-search guide after its fact-check: say CiteGuild does not accept API keys in query strings, follow OpenAI's wording on `~/.codex/.env` (restart after editing), add the run-once-by-hand approval caveat to the `codex exec` FAQ, note that a Copy prompt key is saved in Codex's local session files and when Copy prompt issues a new key, and soften untested claims about `codex mcp list` and per-machine setup.

## 2026-12-11

- Publish a guide to adding source search to a Codex writing workflow: install the public CiteGuild plugin with `codex plugin add`, give Codex the API key through `CITEGUILD_API_KEY` in `~/.codex/.env` without pasting it into chat, check the connection, route claims to the right tool, add an `AGENTS.md` source rule and run the search from `codex exec`. Link it from the MCP section of the source-selection guide.

## 2026-12-09

- Refresh Ahrefs Domain Rating daily and reflect successful checks in the same UTC day’s site history.

- Publish a guide to adding source search to a Claude Code blog workflow: install the public CiteGuild plugin, sign in with OAuth, search member articles after claims are drafted, keep results as unverified candidates, and note what changes in `claude -p` runs and when to skip the step. Link it from the MCP section of the source-selection guide.

## 2026-12-08

- Keep MCP clients on HTTPS when they connect to the advertised `https://citeguild.com/mcp` resource. The trailing-slash redirect is now relative, so it no longer sends requests, including any API key header, through a cleartext `http://` hop behind the TLS proxy.

## 2026-12-07

- Publish a comparison of source MCP servers by job: scholarly records (OpenAlex), reference checks (CiteMe), open-web search (Exa, Tavily) and member articles (CiteGuild), with access rules checked against each provider's documentation, honest cases where CiteGuild is the wrong choice and routing rules for writing agents. Link it from the source-selection guide.
- Patch the locked lxml-html-clean dependency from 0.4.5 to 0.4.7 to clear CVE-2026-141555 without weakening the dependency audit gate.

## 2026-11-30

- Use a practitioner question across the source-search walkthroughs and distinguish an unavailable index from an empty result or missing authentication.

## 2026-11-27

- Show the latest sitemap sync state in site details instead of labeling a newly queued request as updated. Point publishers to Pages after processing or to the dashboard for recovery.

## 2026-11-24

- Repair CLI onboarding: install a pinned Go module revision, select the .com API before authentication, and enter the member key without putting it in shell history. New source builds default to the .com API.

## 2026-11-20

- Show publishers where to go after completing the research methods worksheet: verify one public article, submit the site sitemap as a member, and check the article in CiteGuild Pages.

## 2026-11-19

- Help publishers diagnose one missing article in the existing SaaS source-readiness guide: check the submitted XML sitemap, confirm the CiteGuild Pages status, then test a relevant query. Preserve intentional exclusions and existing indexing behavior.

## 2026-11-18

- Clarify Source of Sources' expert replies and separate journalist-submission path in the existing HARO comparison, including the first personal-email verification step. Replace unsupported feature-absence claims with sourced workflow tradeoffs and route published-evidence seekers to the existing agent guide; retain the title and original publication date.

## 2026-11-17

- Explain member invitation links, codes, rejected-code recovery and existing-account sign-in on the membership page. Link signup to that help in a new tab so entered form details remain in place; invitation checks, registration controls and analytics consent stay unchanged.
- Patch the locked dnspython and OpenTelemetry dependency family to clear existing CI security advisories without weakening the audit gate.

## 2026-11-10

- Give source-seeking visitors direct MCP, CLI, and REST walkthrough links on
  the homepage and membership page, clarify that members can search without
  adding a site, and reuse consent-gated CTA analytics for navigation intent.

## 2026-11-07

- Add a publisher checklist for revised articles: accurate sitemap dates, refresh versus discovery, and checking the current source before citing; retain the existing SaaS workflow URL and update its content date.

## 2026-11-06

- Add an optional, source-checked survey record to the existing publisher methods guide and ungated Markdown worksheet. Keep recruitment, exact question context, question-level counts, calculations, and limits together without collecting respondent data or creating a competing article.

## 2026-11-04

- Add a bounded empty-search recovery walkthrough to the existing source-selection guide and public agent instructions: distinguish failures from no candidates, explain exact language/site-host filters, preserve required constraints, and route unsupported claims to primary or broader research.

## 2026-11-03

- Unblock worker readiness by ensuring the existing schedules without synchronous recovery sweeps during deployment. Retain manual one-off sweep behavior and all existing recovery cadences; do not add schedules or weaken release checks.

- Add a public, blank source-evidence worksheet and a worked source-independence example to the existing AI-writing guide. Keep the download tied to the published fields, ungated, read-only, and outside the sitemap; preserve unknown evidence and avoid automated-verification claims.
- Keep Markdown blog-table body text readable in dark mode by inheriting the surrounding typography color.

## 2026-11-02

- Add a source-checked Qwoted versus HARO decision guide to the existing roundup, distinguishing human expert pitches from writing-agent source retrieval. Correct Qwoted's current monthly/annual billing, explain when pitch credits are spent, and cite its AI-pitch rules without changing the article title or original publication date.

## 2026-11-01

- Explain the XML-sitemap and public-HTML inputs on the existing publisher source-readiness page, with source-checked Ghost canonical/access examples and a matching FAQ. Distinguish AI-discovery exports and protected evidence without changing ingestion behavior or promising citations.

## 2026-10-31

- Patch locked joserfc to 1.7.6 to resolve the dependency advisories blocking CI; retain the security gate and verify MCP/OAuth compatibility.
- Add a public, OAuth-first MCP connection path and access/error guidance to the existing source-selection guide, linked directly from the homepage. Preserve invitation-only access, private API-key setup, the article title, and its original publication date.

## 2026-10-29

- Add a source-checked REST first-search example to the existing AI-writing source guide, with credential handling, empty-result/error distinctions, and a link from the member API introduction. Preserve the original title and publication date.

## 2026-10-28

- Upgrade locked Authlib to 1.9.1 and dnspython to 2.9.0 to clear the dependency advisories blocking CI; retain the security gate and verify MCP/OAuth compatibility.
- Add an ungated editable Markdown download to the publisher research methods guide. Export its existing methods and benchmark fields from the article so they stay aligned; accept no research submissions and serve the attachment with a `noindex` header.

## 2026-10-27

- Clarify HARO email, Connectively direct answers, and Featured PR workflows in the HARO alternatives guide; disclose Connectively’s free answer and daily-alert limits with current official sources. Preserve the article’s original publication date and title.

## 2026-10-24

- Patch the existing FastMCP dependency to 3.4.10 to resolve the security finding that blocked CI; retain the audit gate and verify MCP/authentication compatibility.

- Connect the SaaS publisher source-readiness workflow to the existing research methods worksheet, explaining what to record and the limits of the fictional example. Align the page's visible update date, schema, and sitemap content date.

## 2026-10-25

- Extend the publisher research methods worksheet with a technical-benchmark record for workload, versions, repeated runs, errors, reproducibility and bounded claims. Preserve its original publication date and existing title; add a direct table-of-contents link.

## 2026-10-23

- Upgrade the existing OpenTelemetry dependency family to 1.45.1/0.66b1 to clear the newly reported tracestate-parsing vulnerability; keep the dependency security gate unchanged.
- Re-verify Qwoted pricing in the HARO alternatives guide, link the current official pricing page, and remove the unverified annual-price claim while preserving other vendors’ original check dates.

## 2026-10-22

- Link membership and both signup options to the public first-search walkthrough. Distinguish member source search from optional publisher sitemap submission, without changing invitation, authentication, or consent requirements.

## 2026-10-21

- Update locked Pillow and certifi releases to resolve the security findings that blocked CI; retain the existing security gate.
- Added a publisher research methods worksheet with a complete fictional audit, explicit exclusions and missing-observation arithmetic, primary-methodology references, and honest publication limits. Linked it from the homepage and blog, with dated sitemap and instructional/FAQ schema.

## 2026-10-20

- Add a claim-by-claim source-routing table and worked research plan to the AI-writing guide, distinguishing primary documentation, web-search APIs, and CiteGuild member articles without claiming they are interchangeable.

## 2026-10-19

- Clarify publisher page indexing states with lifecycle-specific recovery guidance, distinguish CiteGuild from Google indexing, and link to source-search and source-quality walkthroughs.

## 2026-10-18

- Serialize production releases and require stable health from the current deployment attempt, including a matching live worker, before reporting deployment success. Keep web load-balancer health independent of worker rollout readiness.

## 2026-10-17

- Preserve retryable status for SDK-wrapped embedding connection failures and timeouts, so source-search clients and existing indexing retries can recover. Keep authentication and other permanent provider errors nonretryable; add network-free real-SDK regression tests.

## 2026-10-16

- Update the locked MCP SDK and Pydantic AI dependencies to patched releases after the required security audit reported vulnerabilities; retain the audit gate and verify search, embeddings, and authentication compatibility.
- Link the member dashboard to CLI setup and the first-source-search walkthrough, so connecting an agent has a concrete next step. Clarify that searching does not require submitting a site; retain protected credential handling.

## 2026-10-13

- Expand the SaaS source-readiness page with a documented, bounded API-retry example and an evidence/limits checklist; distinguish proposed tests from observed results.
- Correct retired paid-membership wording in FAQ structured data and align the visible FAQ. Add content-date metadata, sitemap freshness, and regression coverage.

## 2026-10-15

- Add a source-checked MCP first-search walkthrough to the AI-writing source guide, with invitation-aware setup links, exact-host exclusions, and clear failure handling.
- Correct the member MCP guide to match dashboard access: active accounts can connect an agent without first submitting a site.

## 2026-10-11

- Keep blog comparison tables inside keyboard-accessible horizontal scroll regions, so the HARO alternatives guide fits mobile screens without hiding columns. Preserve table headings and links in server-rendered HTML.

## 2026-10-12

- Distinguish public guide engagement on existing consented pageviews and label
  backend product events with the configured service hostname, without changing
  consent, exposing private paths, or treating retrieval as a citation.
- Cover analytics navigation/clearing and host provenance with regression tests;
  document rollout and attribution limits.

## 2026-10-10

- Publish a source-selection guide for AI writing agents with a claim-level evidence checklist, verified CLI example, HowTo schema, and homepage/blog discovery links.
- Keep blog prose, metadata, links, and source-selection diagrams readable in dark mode.
- Align SEO configuration with the verified citeguild.com Search Console property while preserving existing private research stores.

## 2026-10-09

- Harden the HARO guide’s canonical/OG/article identity against future domain changes, make internal links domain-independent, and add rendered metadata regression coverage. Refresh stale SEO membership/domain guidance while preserving private research history.

- Correct the HARO alternatives article canonical, structured-data item URL, and internal links to citeguild.com after the domain migration.

- Point automated IndexNow notifications at citeguild.com and isolate its checkpoint from the retired .dev domain so the new sitemap receives a fresh submission.

## 2026-10-08

- Move transactional and error email sending to `rasul@citeguild.com` through `mg.citeguild.com`, matching the new public domain. Preserve the previous domain for rollback and retain suppression lists.

- Add a public IndexNow ownership proof and revision-verified notifications after successful deployments and hourly sitemap change checks. Submit only CiteGuild public pages; retain successful checkpoints for additions, changes, and removals. Add transport, retry, and checkpoint regression tests and operator documentation.

# Changelog

## 2026-11-09

- Clarified SourceBottle's free replies versus optional human-run profile pitching in the existing HARO comparison, with dated official sources and no coverage guarantees.

## 2026-10-08

- Send transactional and error emails from `rasul@citeguild.dev` via the dedicated Mailgun domain `mg.citeguild.dev`; align production sender defaults and local environment examples.

## 2026-10-02

### Removed

- Remove the analytics consent notice from public and signed-in pages, preserving existing analytics choices and the default opt-out.

### Fixed

- Update locked PyJWT to 2.15.1 and urllib3 to 2.8.0 to clear dependency security advisories blocking CI.

- Style the passkey verification login step with the CiteGuild light/dark shell, make passkey verification the primary action, and correctly label recovery codes instead of implying an authenticator app is required.
- Explain old-domain passkey recovery and the extra verification enabled by registering a passkey; preserve allauth MFA, CSRF, cancellation, and single-use recovery-code enforcement.

## 2026-09-29

### Removed

- Remove this repository's ReviewGate PR-review GitHub Actions workflow; retain application CI and deployment workflows.


All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
with release sections grouped by ISO 8601 date headings (`## YYYY-MM-DD`).

## 2026-09-29

- Make membership free across dashboard, site management, indexing, API, and MCP search; disable new checkout sessions while retaining legacy billing management and webhooks.
- Require valid member invitations for password, passkey, and social registration; add reusable per-user invite links/codes in Settings and preserve email verification and signup pause controls.

### Added

- Record immutable daily UTC snapshots of Domain Rating, indexed pages, incoming/outgoing links and unique domains. Add owner-scoped 30/90/365-day history charts and accessible values on site details; unknown values and missed days remain gaps.

### Fixed

- Stabilized dashboard table column widths, truncated long sitemap URLs, and
  kept domain counts and sync timestamps on one line. Compact indexing-history
  summaries retain their full breakdown on hover; mobile scrolling stays within
  the table.

## 2026-09-28

### Changed

- Replaced dashboard project cards with a horizontally scrollable table, keeping
  every project’s sitemap, Domain Rating, page/link totals, sync state, and
  management actions together in one row.

## 2026-09-19

### Fixed

- Persist site-deletion vector cleanup in PostgreSQL and retry it after broker
  or worker failures, so a completed deletion no longer returns a misleading 500.
- Render missing-page responses without database-backed context processors,
  preserving 404 responses when a database connection is unavailable.
- Refresh vulnerable transitive HTTP client dependencies required by the
  production security gate.

## 2026-08-31

### Added

- Added a compact admin network overview with 7-day, 30-day, 90-day, and
  all-time views of active cross-site detected citations.

### Changed

- Made the Ruff cyclomatic-complexity ceiling of 10 explicit and documented the
  expectation that complex functions are simplified rather than suppressed.

## 2026-08-15

### Fixed

- Made the dashboard's protected Copy Prompt action work in browsers that
  require clipboard writes to begin within the original click gesture.

### Changed

- Moved the agent setup prompt to the top of the paid dashboard, made it
  immediately visible before a site is added, and clarified its wording.

## 2026-08-12

### Changed

- Added distinct in-network linking-domain and linked-domain counts to the site
  overview, excluding external and same-site links from both totals.
- Refined the site overview into three responsive metric cards and made sitemap
  management settings permanently visible below the overview.
- Added distinct in-network domain totals beneath incoming and outgoing link
  counts on each dashboard site card.
- Added a compact domain overview to the network-links page, showing the top
  member domains and their detected-link totals for each direction.

## 2026-08-11

### Changed

- Reduced the copyable agent setup prompt to the CiteGuild skills repository
  and the account API key so the receiving agent can follow the repository's
  current installation instructions.
- Simplified the authenticated dashboard into a responsive site-summary grid
  with indexed-page totals, compact Domain Rating badges, and observed inbound
  and outbound link counts.
- Added owner-scoped Indexed pages and Network links views so site details can
  stay lightweight while large article and member-link histories remain
  paginated and navigable.

## 2026-08-06

### Added

- Created an encrypted, hashed API key for every new account and added a
  protected non-cacheable endpoint that copies the full key-bearing agent prompt
  while dashboard HTML contains only a redacted preview.
- Linked the official installable Claude Code and ChatGPT/Codex plugin repository
  from the authenticated MCP setup guide with copy-ready install commands.
- Added a source-backed SaaS link-building page that explains CiteGuild's
  publish, index, retrieve, editorial-decision, and citation-observation loop
  without promising placements or requiring outreach, credits, or link swaps.

### Changed

- Made the Codex setup prompt store `CITEGUILD_API_KEY` in `~/.codex/.env`, use
  API-key MCP authentication, restart, and verify with `get_user_info` instead
  of starting OAuth. Existing hash-only accounts receive a newly rotated key
  only when they explicitly copy the protected prompt.
- Expanded the dashboard's copyable AI-agent prompt with the official CiteGuild
  plugin repository, Codex install and enabled-state verification commands,
  OAuth-first connection checks, and an explicit new-session handoff when newly
  installed plugin tools cannot be loaded in place.
- Refocused the SEO competitor roadmap on backlink-exchange workflows, moved
  direct exchange products into validation, and removed Tavily and Exa from
  planned comparison pages because CiteGuild is not a general programmatic
  web-search product.

## 2026-08-05

### Added

- Added a source-verified guide to seven current HARO alternatives, including a
  decision framework for journalist requests versus persistent agent retrieval,
  enriched blog schema, and contextual homepage and pricing links.
- Added an owner-scoped sitemap details page with indexing and sync status,
  paginated cross-site links given and received, editable site metadata, safe
  confirmed deletion, and dashboard navigation.
- Added reusable product, organization, FAQ, breadcrumb, and article JSON-LD
  builders, homepage product schema, and stable feature anchors for future SEO
  page families.
- Added the measured CiteGuild SEO sprint roadmap, persistent brand and internal-link
  context, connected-tool evidence, and private Rowset research locators for phased
  organic-search execution.
- Added privacy-safe Sentry browser error capture, page-load and navigation
  tracing, Web Vitals, and same-origin trace propagation to the existing Django
  errors, logs, traces, and profiling integration.

### Fixed

- Dashboard site pagination now counts the owner-scoped project list directly
  and hydrates only the visible page with bounded aggregate queries, avoiding
  the repeated multi-join count that dominated production page loads. Per-site
  link totals also exclude preserved legacy same-site edges.
- OpenRouter agent and embedding requests now share explicit CiteGuild app
  attribution instead of leaving deferred embedding requests unattributed.
- Sentry releases now fall back to the immutable image commit when no explicit
  Sentry or service release is configured.
- Production deploys now pin the CapRover CLI to the last known-good release,
  avoiding the conflicting deploy flags introduced in CapRover CLI 2.4.0.

### Changed

- Marked the generic technology-stack page `noindex` and removed it from the
  public sitemap while retaining it as a transparency page.
- Adopted a plainspoken source-discovery and backlink-outcome direction across
  shared public navigation, landing copy, and footer; retained the Guilded mark
  and paid-only $10 monthly membership.
- Carried the same sparse direction into the authenticated dashboard, settings,
  and admin surfaces; removed Docs from app navigation and hid shortcut keycaps.
- Reworked the unsubscribed dashboard into a compact onboarding empty state
  without the previous double-divider gap.
- Refocused the paid dashboard on a small site collection: one modal Add Site
  action, hostname-derived names with later renaming, and indexing plus
  detected-link data grouped by site instead of global KPI/activity sections.

## Types of changes

**Added** for new features.
**Changed** for changes in existing functionality.
**Deprecated** for soon-to-be removed features.
**Removed** for now removed features.
**Fixed** for any bug fixes.
**Security** in case of vulnerabilities.

## 2026-08-09

### Added

- Added free Ahrefs Domain Rating enrichment for newly submitted sites, monthly
  background refreshes, durable last-successful values, and attributed
  dashboard and sitemap-detail display.
- Added a resumable, rate-limited management command for backfilling Domain
  Rating across existing sites from inside the application container.

## 2026-08-04

### Added

- Added an installable, dependency-free Go CLI for agent and shell search with
  secret-safe configuration and authentication checks, readable and stable v1
  JSON output, bounded HTTP behavior, deterministic exit codes, native CI, and
  checksum-backed Linux amd64 and macOS arm64 release automation.

## 2026-08-03

### Fixed

- Detected links given/received and citation aggregates now count only
  cross-site links inside the CiteGuild member network, excluding external and
  same-site links while retaining the underlying crawl observations.

## 2026-08-02

### Fixed

- Stripe webhooks now ignore unrelated products in the shared LVTD account and
  mutate CiteGuild billing state only for the configured monthly Price.
- Stripe Checkout now validates live Stripe SDK Price objects without treating
  them as plain dictionaries, while preserving the fail-closed $10 plan check.
- Crawl recovery now clears every stale queued broker reservation, including
  task IDs left behind after a worker replacement, so phantom in-flight work
  cannot consume a site's concurrency slots indefinitely.
- Sitemap page dispatch now reserves only the available per-site worker slots
  and refills each slot after a page finishes, so large crawls cannot stall
  after their first concurrent batch.
- Hosted MCP now uses stateless Streamable HTTP so authenticated multi-call
  clients remain reliable across the three production Gunicorn workers.

### Changed

- The browser favicon, public and authenticated navigation, and publisher
  metadata now use the CiteGuild guild mark.
- Replaced generic policy copy with CiteGuild-specific crawler, semantic search,
  public indexing, data processing, billing, abuse, and no-guaranteed-backlink
  terms that match the deployed MVP.

### Added

- Added the evidence-linked launch checklist, named operator ownership,
  component and abuse incident paths, metric cadence, production failure
  exercise, and explicit launch/no-launch risks.
- Added private encrypted daily PostgreSQL backups with bucket-scoped storage,
  daily/weekly/monthly retention, integrity checks, failure alerts, and an
  isolated PostgreSQL restore plus Qdrant rebuild recovery runbook.
- Production deploys now validate required configuration up front, pin the
  CapRover action, and gate worker rollout on the exact expected release plus
  the public aggregate health contract for PostgreSQL, Redis, and Qdrant.
- Codified the five-service CapRover topology, private networking, persistent
  volumes, dependency health, immutable image identity, scheduler ownership,
  deployment order, and rollback boundary with tested Compose/workflow parity,
  including portable Qdrant readiness and explicit HTTP 200 web health probes.
- Added a dedicated real-service MVP acceptance lane covering paid site
  submission, article indexing, semantic search, detected links, Redis, pinned
  dependency audits, documented risk coverage, and explicit smoke budgets.
- Added a documented, allowlisted paid-to-citation PostHog contract with
  server-truth conversions, deterministic retry deduplication, safe reliability
  and unit-cost inputs, and privacy tests that exclude content, URLs, and PII.
- The dashboard now presents bounded owner-scoped site pagination, current sync
  progress and safe errors, account indexing totals, and paginated detected
  links given/received with accessible empty and historical states.
- Normalized outbound observations now resolve into durable detected network
  links with historical URL matching, lifecycle reconciliation, owner-scoped
  detail queries, and page/site citation aggregates without attribution claims.
- Outbound article links now strip an explicit allowlist of campaign tracking
  identifiers while preserving query semantics and atomic observation history.
- Confirmed article lifecycle reconciliation now handles repeated sitemap
  omissions, terminal 404/410 responses, redirects, reappearance, and Qdrant
  deactivation while preserving article and crawl history.
- Active paid sites now receive jittered daily sitemap reconciliation through a
  named, idempotent Django Q2 schedule with PostgreSQL claims, selective
  new/changed/stale page work, visible failures, and an owner-scoped manual retry.
- The dashboard now reveals a credential-safe Copy Prompt after the first site
  submission, with provider-neutral MCP/API onboarding, current public URLs,
  explicit source-evaluation guardrails, and linked key rotation guidance.
- Added the authenticated `search_member_articles` Streamable HTTP MCP tool on
  the shared v1 semantic-search contract, with bounded inputs, safe errors,
  bearer/OAuth integration coverage, and Codex/Claude Code setup guidance.
- Authenticated `/api/v1` endpoints now expose shared semantic search, account
  state, bounded owner-scoped project listing/detail/creation, stable errors and
  request IDs, and atomic per-key rate limits through generated OpenAPI docs.
- A versioned shared semantic-search service now embeds bounded queries, searches
  the active paid-member corpus, applies language and exact-domain exclusions,
  reauthorizes every Qdrant hit through PostgreSQL, and returns deterministic
  public-safe results with content-free latency and failure telemetry.
- Initial sitemap syncs now orchestrate fetch, extraction, PostgreSQL article
  persistence, whole-article embedding, and Qdrant upsert as one retryable page
  workflow. Progress reaches success only after durable search publication;
  repeated runs reuse the article, embedding, and vector, while partial failures
  remain visible and resumable.
- Qdrant now has an idempotent cosine collection contract, authenticated
  startup and health checks, stable article upsert/deactivation, tenant-scoped
  bounded search, and a PostgreSQL-authoritative rebuild command. Local Compose
  persists an API-key-protected Qdrant service.
- Active extracted articles can now produce one durable, content-addressed
  whole-article embedding with bounded deterministic input, explicit model and
  dimension metadata, safe retry classification, and privacy-safe usage and
  latency metrics.
- PostgreSQL now retains tenant-owned article identities, normalized content
  hashes, source URL aliases, append-only crawl attempts, lifecycle timestamps,
  and reconciled outbound-link observations without storing raw HTML.
- Page workers now deterministically extract bounded article text and canonical
  metadata with Trafilatura, persist immutable extraction results, honor
  noindex directives, and reject unsupported, empty, oversized, or off-host
  content without retaining raw HTML.

## 2026-08-01

### Changed

- Billing now offers one fixed $10 USD monthly subscription with Stripe-hosted
  Checkout and portal management, synchronous server-side access truth,
  durable webhook receipts, stale-event protection, and a reusable paywall.
- Replaced generic generated agent context with aligned CiteGuild product,
  architecture, structure, design, and analytics contracts covering the
  $10/month sitemap-to-search MVP, explicit non-goals, hostile-content and
  tenant-isolation boundaries, CapRover topology, real validation commands,
  and the Rowset/PR ship workflow.

### Added

- Durable Django Q2 sitemap/page jobs now provide idempotent enqueueing,
  bounded retries, per-site concurrency, progress, cancellation, and recovery.
- XML sitemap indexes now produce deterministic, host-scoped candidate
  inventories with bounded recursion, gzip handling, and atomic promotion.
- Sitemap-only dashboard and API submission now validate bounded XML through
  the shared SSRF-safe transport and create one durable, idempotent initial-sync
  request with retry-safe error responses.
- A shared SSRF-safe crawler fetch client now pins validated public DNS answers,
  revalidates redirects, and bounds response types, encodings, time, size,
  concurrency, and per-host request pace.
- Add the subscription-aware dashboard onboarding shell, owner-scoped site
  list, and accessible Add Site flow.
- Account-owned `Project` records now model submitted sites with global
  normalized-host uniqueness, unlimited paid-account membership, owner-scoped
  services, suspension/reactivation audit history, and sync eligibility gates.
- A shared typed runtime configuration contract now validates production
  database, Redis, Qdrant, Stripe feature-gate, embedding, crawler, scheduler,
  and process settings, with a secret-safe fingerprint reported by web and
  worker startup.
- ADR 0001 defines the CiteGuild MVP systems of record, domain entities,
  lifecycle states, stable identifiers, unique constraints, idempotent worker
  boundaries, shared API/MCP/CLI search contract, failure recovery, and
  CapRover deployment topology.
- CiteGuild can now construct a shared authenticated Qdrant client from
  environment configuration, without creating collections or writing vectors.
- Production now has a private, API-key-authenticated Qdrant 1.18.3 service
  with persistent storage and matching web/worker connection configuration.

### Fixed

- Stripe SDK Event objects are normalized to plain dictionaries after signature
  verification so production webhooks use the same safe contract as tests.
- The agent development preflight now runs a low-noise typed baseline inside
  the locked project environment, and GitHub CI executes the same check.
- Local MinIO startup now uses the current client command and credentials and
  bucket settings that match `.env.agent.example`.
- Host and Compose development servers now run the ASGI application so the
  documented local path exposes UI, API, OAuth discovery, and MCP together.

## 2026-07-31
### Changed
- PostHog analytics now use opt-in consent, manual privacy-safe pageviews,
  bounded first/latest-touch attribution, optional first-party browser proxying,
  and profile-ID-based lifecycle events without email or raw URL properties.
- AI-enabled projects can separately opt into content-free Pydantic AI model
  and embedding performance spans.
- Logging now uses canonical dotted event names, binary outcomes,
  OpenTelemetry-style request/job/resource fields, and privacy-aware scalar
  context across console, JSON, and Sentry output.
- PostHog now receives a strictly allowlisted, fail-open clone of application
  logs through batched OTLP export when `POSTHOG_LOGS_ENABLED=True`.
- PostHog now records privacy-filtered MCP protocol and tool usage without
  argument values, tool responses, or exception payloads.
- Changelog entries now use date-based headings instead of version-based
  release placeholders.
- CI now runs parallel Python quality, frontend, and pytest jobs. Pytest uses
  `citeguild.test_settings` for local cache/media/email
  and Django Q2 isolation, strict markers, and slow-test duration reporting.
- Frontend assets now use Tailwind CLI plus Django staticfiles instead of a JavaScript bundler.
- AI-assisted development guidance now uses tool-neutral `AGENTS.md` files
  instead of agent-vendor-specific instruction files.
- Deployments now use one shared Docker image, one CapRover deploy workflow, and explicit `APP_PROCESS_TYPE` guards to choose server vs. worker at runtime.
- Align template runtimes on Python 3.14.5, Django 6.0.5, Node.js 24.15.0 LTS, PostgreSQL 18, and Redis 8.6.3.
- Sentry setup now includes release metadata, configurable tracing/profiling/log settings, logging breadcrumbs/events, and the `before_send` hook by default.
- Logging now uses plain Python `logging` call sites with explicit `extra={...}` structured fields, console output in development, structured JSON in production, and request correlation fields.
- Product AI dependencies now use `pydantic-ai-slim[openai]` for the
  OpenRouter-backed starter code instead of the full Pydantic AI meta-package.
- Transactional email logs now record template context keys/count only, avoiding context values that may contain verification codes or reset tokens.
- Frontend documentation now shows HTMX partial responses with explicit partial
  templates rather than unsupported template-fragment suffixes.
- Blog posts now render from repo-tracked Markdown files in `apps/pages/posts`
  instead of a database-backed blog model or internal admin API.

### Added
- Bootstrapped the CiteGuild repository from Djass's current
  `django-saas-starter` baseline with all generator features enabled except
  DigitalOcean deployment, and recorded the reproducible inputs in
  `djass-manifest.json`.
- Opt-in mutmut mutation testing for service and utility behavior kernels, with
  Django import-path handling, Makefile commands, and a documented survivor
  workflow.
- Schemathesis-powered API property tests that exercise the Django Ninja
  OpenAPI contract with test-owned authentication, including `make api-fuzz`
  for focused local runs.
- Hypothesis property-based testing, including a generated API-key round-trip
  invariant, Django database-test guidance, and seed-based failure reproduction
  commands.
- Local quality command contract in `docs/quality.md`, with Makefile targets
  for local CI, touched-area checks, frontend checks, migration checks, Django
  checks, pytest, static analysis, and typing visibility.
- No-Docker local terminal development path with `.env.terminal.example`,
  `terminal-*` Makefile targets, generated docs, and
  `.agents/skills/local-terminal-development`.
- PGSandbox MCP testing guidance, including `.agents/skills/pgsandbox-testing`
  and `make test-local-postgres` for disposable local Postgres checks.
- Alpine.js skill in `.agents/skills/alpinejs-django` covering Django template patterns, safe data passing, accessibility, and HTMX coordination.
- Django Ninja skill in `.agents/skills/django-ninja` covering API endpoints,
  schemas, routers, authentication, OpenAPI docs, and API tests.
- Django Q2 skill in `.agents/skills/django-q2` covering background tasks,
  schedules, `qcluster` workers, Redis broker defaults, testing, and ORM broker
  fallback.
- Django/HTMX coding-agent skill in `.agents/skills/django-htmx` covering
  server-rendered partial updates, forms, swaps, events, response headers, and
  Alpine.js coordination.
- CapRover deployment skill in `.agents/skills/caprover-deployment` covering split server/worker setup, per-app deploy tokens, API/CLI-only provisioning, and verification.
- Cross-agent Pydantic AI skills in `.agents/skills/` when `use_ai` is enabled.
- Fly.io deployment support with `fly.toml`, web and worker process groups, migration release commands, and `DATABASE_URL` support.
- HTMX, django-htmx middleware, Alpine.js, and frontend rules for Django-native interactivity.
- `ALLOW_SIGNUPS` environment flag (default `True`) to pause new email/social registrations while keeping existing user logins available.
### Removed
- Stimulus, Webpack, `python-webpack-boilerplate`, manifest loading, and generated Webpack configuration.
- Structlog, django-structlog, and structlog-sentry dependencies.

### Fixed
- PostHog task tests now assert the configured runtime environment instead of
  assuming every test run uses the development environment.
- Test settings now allow the WSGI hosts used by Django and Schemathesis so the
  OpenAPI property suite can load the schema in CI.
- S3-compatible media storage now includes the direct `boto3` runtime dependency
  required by `django-storages`.
- Local Docker Compose now waits for the frontend watcher to finish its first asset build, and `npm run watch` now keeps browser modules in sync while editing JavaScript.
- SEO metadata now uses project-scoped social tags/schema data, keeps private auth/app pages out of indexing, and limits blog listing/sitemaps to published posts.
