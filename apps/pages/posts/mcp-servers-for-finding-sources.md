---
title: "Which MCP Server Should Your Writing Agent Use to Find Sources?"
description: "Match each source job to the right MCP server: scholarly search, reference checks, open-web search, or published practitioner articles."
published_at: "2026-12-07"
updated_at: "2026-12-19"
author: "CiteGuild"
keywords: ["MCP server for citations", "MCP server for finding sources", "citation MCP server", "research MCP server"]
topics: ["AI writing agents", "MCP", "source selection", "citation verification"]
related: [restrict-ai-agent-web-search-domains, find-sources-ai-writing, claude-code-blog-sources]
item_list:
  - name: OpenAlex MCP
    url: https://github.com/ourresearch/openalex-mcp-server
  - name: CiteMe MCP
    url: https://citeme.app/mcp
  - name: Exa MCP
    url: https://exa.ai/docs/get-started/exa-mcp
  - name: Tavily MCP
    url: https://docs.tavily.com/documentation/mcp
  - name: CiteGuild MCP
    url: https://citeguild.com/blog/find-sources-ai-writing#search-with-mcp
faqs:
  - question: "Which MCP server is best for finding citations?"
    answer: "It depends on the source the sentence needs. Use a scholarly index such as OpenAlex for papers and citation trails, a reference checker such as CiteMe for an existing bibliography, a web-search server such as Exa or Tavily for current pages on the open web, and CiteGuild for relevant articles from participating publishers."
  - question: "Can one MCP server cover every kind of source?"
    answer: "Not well. Each server searches a different corpus and returns a different kind of evidence. Connect the servers your articles actually need and tell the agent which one answers which kind of claim."
  - question: "Does a 'not found' result mean a citation is fabricated?"
    answer: "No. CiteMe's own documentation says a missing record needs human review and is not proof of fabrication, because grey literature, regional journals and very recent work are often absent from scholarly indexes."
  - question: "Is CiteGuild a web-search MCP server?"
    answer: "No. CiteGuild searches articles that participating publishers have submitted through their sitemaps. Use a web-search server for pages outside that member network and read the original source whichever route you use."
  - question: "Do I need an account to use these servers?"
    answer: "It varies. On December 7, 2026, CiteMe documented anonymous use with daily quotas, Exa allowed a keyless trial of search and fetch, Tavily documented keyless search and extract for clients that send its keyless header, OpenAlex required sign-in and ran queries on your own API key, and CiteGuild required a free member account."
---

An MCP server for finding sources is only as useful as the corpus behind it. Before you connect another one to your writing agent, decide what kind of evidence the sentence needs: a peer-reviewed paper, a check on a reference you already have, a current page on the open web, or a practitioner's published write-up. Each of those is a different job, and the servers that do them well are different too.

This guide matches four source jobs to MCP servers whose tools and access rules we verified against their own documentation on December 7, 2026. It covers what each returns, when to choose it, and the mistake an agent makes when it treats the result as proof. It is a workflow comparison, not a measured ranking of search quality, coverage, or speed.

On this page: [the four jobs at a glance](#jobs-at-a-glance), [scholarly literature](#scholarly-literature), [checking references](#checking-references), [the open web](#open-web), [practitioner articles](#practitioner-articles), [where CiteGuild is the wrong choice](#where-citeguild-loses), [routing rules for your agent](#routing-rules), and [questions](#questions).

<h2 id="jobs-at-a-glance">The four source jobs at a glance</h2>

| Source job | MCP server | Remote endpoint | Access on Dec 7, 2026 | What it cannot tell you |
| --- | --- | --- | --- | --- |
| Find scholarly papers and trace citations | OpenAlex | `https://mcp.openalex.org/mcp` | Sign-in required; queries run on your OpenAlex API key | Whether a paper supports the sentence you wrote |
| Check references you already have | CiteMe | `https://citeme.app/api/mcp` | Anonymous use with daily quotas; API keys available | Whether a matched record's year, journal, or pages are correct |
| Find current pages on the open web | Exa or Tavily | `https://mcp.exa.ai/mcp`, `https://mcp.tavily.com/mcp/` | Keyless search with conditions; API key or sign-in for more | Whether a page is original reporting or a copy of it |
| Find practitioners' published articles | CiteGuild | `https://citeguild.com/mcp/` | Free membership (early access, via the waitlist) | Anything outside participating publishers' sites |

Every row has the same caveat: retrieval finds candidates. Your agent still has to open the original and read the passage before it attaches a citation.

<h2 id="scholarly-literature">Scholarly literature: OpenAlex</h2>

Choose a scholarly index when the claim rests on research: a study's finding, a measured effect, or who has cited a paper since it appeared. The [official OpenAlex MCP server](https://github.com/ourresearch/openalex-mcp-server) exposes read-only tools for that work, including `search_works` for keyword or semantic search with filters, `get_work` for a full record by OpenAlex ID, DOI, PMID, or PMCID, and `list_citations` for the works that cite a paper or that it references.

Its access model is worth knowing before you plan a workflow around it. The server is an OAuth 2.1 provider: you sign in at openalex.org, and every query runs on your own OpenAlex API key and budget. Its documentation says free keys get $1 a day, that some tools are free while others are priced, and that there is no shared key or anonymous access.

**The mistake to avoid:** an abstract that mentions your topic is not support for your sentence. Have the agent record which finding it is relying on, the population and conditions behind it, and whether the paper's own limitations narrow the claim.

<h2 id="checking-references">Checking references you already have: CiteMe</h2>

Use a reference checker after a draft, a model, or a contributor has already produced citations. [CiteMe's MCP server](https://citeme.app/mcp) offers three tools: `check_references` verifies raw bibliography text, `search_citations` finds a work by topic, title, author, DOI, or ISBN, and `format_citation` styles metadata you already have. OpenAlex's `resolve_references` tool covers a similar check for up to 25 citations per call.

CiteMe documents anonymous access with limits: 20 tool calls a day per client, 50 a day per IP address, and a smaller shared budget for `check_references`. Read its result labels before you automate on them. CiteMe states that a `NOT FOUND` reference needs human review and is not proof of fabrication, because grey literature, regional journals, and very recent work are often missing from scholarly indexes. In its own [test of the anonymous MCP setup](https://citeme.app/mcp) on August 9, 2026, 117 of 160 correct references were verified, so a miss on a real source is expected, not exceptional.

**The mistake to avoid:** treating a match as a clean citation. CiteMe notes that a wrong year, journal, volume, or page range on a real source usually still comes back matched. A match tells you the work exists; it does not check the details, or whether the work supports the sentence.

<h2 id="open-web">The open web: Exa or Tavily</h2>

Use a web-search server when the source is outside any curated corpus: a vendor announcement, a government page, this week's release notes, or a publication you know by name. Both offer a hosted endpoint you can try without an API key.

- **[Exa MCP](https://exa.ai/docs/get-started/exa-mcp)** connects at `https://mcp.exa.ai/mcp` and provides web search and page fetching by default, plus Exa Agent tools when you sign in or use an API key. Exa documents that search and fetch work without an API key at a free rate limit.
- **[Tavily MCP](https://docs.tavily.com/documentation/mcp)** connects at `https://mcp.tavily.com/mcp/` and provides `tavily_search`, `tavily_extract`, `tavily_crawl`, `tavily_map`, and `tavily_research`. Tavily documents keyless access to search and extract when the client sends the `X-Tavily-Access-Mode: keyless` header; clients that only accept a URL need an API key or sign-in.

Both reach far beyond a member network. Both document date and domain filters in their search APIs; on Exa's MCP server they are in the opt-in `web_search_advanced_exa` tool. A [comparison of search API domain filters](/blog/restrict-ai-agent-web-search-domains#filters-compared) covers how each one treats subdomains, paths and block lists. That makes them the right route for time-sensitive claims and for organizations that will never be in a member corpus.

**The mistake to avoid:** citing the first page that repeats a fact. The open web is full of articles rewriting the same press release. Have the agent follow the chain back to the original announcement, filing, or data, and cite that.

<h2 id="practitioner-articles">Practitioners' published articles: CiteGuild</h2>

Some claims need a practitioner's experience rather than a paper or a press release: how a team migrated a database, what broke when they rolled out a feature, or how they set up an evaluation. Those sources are usually independent blogs and engineering write-ups.

CiteGuild indexes whole articles from sites that members submit through their XML sitemaps. Its MCP server, at `https://citeguild.com/mcp/`, has a `search_member_articles` tool that accepts a question or draft passage, a result limit of up to 50, an optional language, and up to 20 excluded domains. Each result returns the article's title, canonical URL, domain, excerpt, relevance score, language, and when CiteGuild last saw the page. Connect with a client that supports OAuth or a member API key; the [MCP walkthrough](/blog/find-sources-ai-writing#search-with-mcp) covers both. Searching requires [free membership](/pricing) (early access, via the waitlist), but you do not need to submit your own site first.

The tool's own description sets the rule: use results as candidate sources and verify them before citing; relevance is not an endorsement or a requirement to link. In practice that means reading the full article. In one of our own test searches, a result's excerpt described a different project from the one in its title. Only the original page could settle what it actually said.

**The mistake to avoid:** treating a miss as proof that no source exists. An empty or weak result means the member network does not cover that claim yet. Move to primary documentation or web search, as the [empty-search recovery steps](/blog/find-sources-ai-writing#recover-empty-results) explain.

<h2 id="where-citeguild-loses">Where CiteGuild is the wrong choice</h2>

CiteGuild solves one of the four jobs. For the other three, another server is the better tool:

1. **Research claims.** CiteGuild does not index scholarly databases, DOIs, or citation graphs. A finding from a clinical trial or a benchmark paper belongs to OpenAlex or the publisher's version of record.
2. **Breadth and recency.** CiteGuild only knows what participating publishers have submitted. For a company announcement, a news event, or any site outside the network, Exa or Tavily will find candidates CiteGuild cannot.
3. **Trying it right now.** CiteMe, Exa, and Tavily document some keyless or anonymous access. CiteGuild needs a member account before the first search, and new accounts come through its waitlist.

<h2 id="routing-rules">Routing rules to give your agent</h2>

Connecting several servers is not enough on its own: agents tend to call whichever tool they think of first. Put the routing in the agent's instructions, organized by claim type rather than by tool:

```text
For each factual claim, decide the source type before searching:
- Research finding or statistic from a study: search scholarly records (OpenAlex).
- Reference already in the draft: check it (CiteMe or OpenAlex resolve_references);
  treat "not found" as "needs review", never as "fabricated".
- Current event, announcement, or a named organization's page: web search (Exa or Tavily),
  then cite the original source, not a copy.
- Practitioner experience or implementation tradeoff: search member articles (CiteGuild),
  then read the full article.
Open the original before citing. If nothing supports the claim, narrow it or remove it.
```

Then make the rule enforceable after the draft exists, not only in the prompt. Prompted citations are unreliable on their own: when [Liu, Zhang and Liang audited four generative search engines](https://arxiv.org/abs/2304.09848), only 51.5% of generated sentences were fully supported by their citations, and 74.5% of citations supported their sentence. A [December 2026 Stack Overflow write-up](https://stackoverflow.blog/2026/12/03/making-an-ai-agent-cite-a-source-for-every-claim/) describes one production answer: code that runs after the model, drops any statement without a valid source link, and withholds the risk conclusion if anything unlinked remains.

For a writing agent, the same idea becomes a short pre-publish check: every factual sentence names a source, every source was opened, and the passage that supports it is recorded next to the claim. Our guide to [finding sources for AI writing](/blog/find-sources-ai-writing#hand-off-evidence) has a field-by-field evidence record you can adapt.

<h2 id="questions">Questions</h2>

### Which MCP server is best for finding citations?

The one whose corpus contains the evidence the sentence needs. Use OpenAlex for papers and citation trails, CiteMe to check an existing bibliography, Exa or Tavily for current pages on the open web, and CiteGuild for relevant articles from participating publishers.

### Can one MCP server cover every kind of source?

Not well. Each searches a different corpus and returns different evidence. Connect the servers your articles actually need, and tell the agent which one answers which kind of claim.

### Does a "not found" result mean a citation is fabricated?

No. CiteMe's documentation says a missing record needs human review and is not proof of fabrication. Grey literature, regional journals, and very recent work are often absent from scholarly indexes.

### Is CiteGuild a web-search MCP server?

No. CiteGuild searches articles that participating publishers have submitted through their sitemaps. Use a web-search server for pages outside that network, and read the original source whichever route you use.

### Do I need an account to use these servers?

It varies. On December 7, 2026, CiteMe documented anonymous use with daily quotas, Exa allowed a keyless trial of search and fetch, Tavily documented keyless search and extract for clients that send its keyless header, OpenAlex required sign-in and ran queries on your own API key, and CiteGuild required a free member account. Check each provider's documentation for current limits before you build on them.
