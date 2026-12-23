---
title: "How to Add Real Sources to an n8n Blog Writing Workflow"
description: "Search CiteGuild for every claim with n8n's MCP Client node, then stop the run if the draft links to a page no search returned. Tested workflow included."
published_at: "2026-12-23"
updated_at: "2026-12-23"
author: "CiteGuild"
keywords: ["n8n blog automation", "n8n blog writing agent", "n8n mcp client", "n8n mcp client tool", "n8n content creation workflow"]
topics: ["AI writing agents", "n8n", "MCP", "source selection"]
related: [stop-ai-inventing-citations, mcp-servers-for-finding-sources, outbound-links-ai-writing]
howto_steps:
  - name: "Save the CiteGuild key as a Bearer Auth credential"
    text: "Create a Bearer Auth credential in n8n, paste the CiteGuild API key as the token, and restrict its allowed domains to citeguild.com."
  - name: "Output one item per claim"
    text: "Have the outline or drafting step return each claim that needs a source as its own item with a claim field holding one full sentence."
  - name: "Search with the MCP Client node"
    text: "Point an MCP Client node at https://citeguild.com/mcp/ over HTTP Streamable, choose search_member_articles, and pass the claim as the query in JSON input mode."
  - name: "Draft from the candidates"
    text: "Give the model the claims with their candidate articles, and tell it to link only a candidate it was given or to narrow the claim."
  - name: "Check every link before publishing"
    text: "Compare the links in the draft with the URLs the searches returned, and stop the run when one does not match."
faqs:
  - question: "Should I use the MCP Client node or the MCP Client Tool node in n8n?"
    answer: "Use the MCP Client node when a step must happen on every run, such as searching for a source for each claim. Use the MCP Client Tool node when an AI Agent should decide whether and when to call the tool. The agent can skip the call, and n8n still marks the run as successful."
  - question: "How do I connect n8n to an MCP server that needs an API key?"
    answer: "Set Authentication to Bearer Auth on the MCP Client or MCP Client Tool node and create a Bearer Auth credential with the key as the token. Choose HTTP Streamable as the server transport unless the server only supports Server Sent Events, which n8n labels deprecated."
  - question: "How do I stop an n8n AI agent from making up links?"
    answer: "Do not rely on the prompt alone. Keep the list of URLs your search steps returned, compare it with every link in the draft in a Code node, and throw an error when a link is not on the list. That proves the page was retrieved, not that it supports the sentence, so a person or a second check still has to read it."
  - question: "Does this work on n8n Cloud?"
    answer: "The workflow uses only built-in nodes: Manual Trigger, Code and MCP Client. We tested it on self-hosted n8n 2.50.18, not on n8n Cloud."
  - question: "Does citing a CiteGuild result earn a backlink or require one?"
    answer: "No. A result is a candidate for the writer to judge. CiteGuild does not require, buy or guarantee links, and citing a member article creates no obligation in either direction."
---

*Tested on December 23, 2026, on self-hosted n8n 2.50.18 against CiteGuild's hosted MCP server. n8n's documentation was checked the same day.*

An n8n workflow that writes blog posts can go from a topic to a published page without anyone opening the sources. If the model makes up a link, nothing in the workflow notices. The run is green and the post is live.

This guide adds two steps that a prompt cannot skip: a search for each claim, and a check that stops the run when the draft links to a page no search returned. You can [download the workflow](/blog/n8n-blog-writing-sources/workflow.json) and import it, or add the nodes to a workflow you already have.

On this page: [which node to use](#which-node), [before you start](#before-you-start), [store the key](#store-the-key), [search each claim](#search-each-claim), [draft from the results](#draft), [check the links](#check-links), [use an AI Agent instead](#ai-agent), [errors and schedules](#errors), [when to skip this](#when-to-skip), and [questions](#questions).

<h2 id="which-node">MCP Client or MCP Client Tool?</h2>

n8n has two built-in nodes for calling an external MCP server, and the choice decides whether your source step always runs.

| | MCP Client | MCP Client Tool |
| --- | --- | --- |
| Where it sits | A normal step in the workflow | Attached to an AI Agent |
| Who decides to call it | The workflow, on every run | The model |
| What you pass in | An expression, such as the claim sentence | Whatever the model writes |
| If the search never happens | No draft is written | The run still succeeds |
| Good for | Required steps | Open-ended research |

We tested the last difference. We gave an AI Agent the CiteGuild tool and replaced the model with a stand-in that returned a paragraph with an invented link and never called the tool. n8n marked the run as successful. A real model will usually call a tool you tell it to use, but nothing in the workflow makes it.

So this guide uses the MCP Client node for the search. The [AI Agent version](#ai-agent) is further down, with a check that catches the skipped search.

<h2 id="before-you-start">Before you start</h2>

You need:

- **An n8n instance.** Ours was self-hosted. Older versions may have a different MCP Client node.
- **A CiteGuild member account.** Membership is free. CiteGuild is in early access: [join the waitlist](/waitlist) and you get a signup link by email. You do not need to submit a site before you search.
- **A CiteGuild API key.** Generate one under **Settings** in your [dashboard](/home). It is shown once.

CiteGuild is not web search. It searches articles that members have submitted, so it suits claims about how something works in practice. An empty result means no member article covers the claim yet. Keep your web search step for news, documentation and statistics.

<h2 id="store-the-key">Store the key as a credential</h2>

In n8n, create a **Bearer Auth** credential and paste the CiteGuild key as the **Bearer Token**. Name it `CiteGuild API key`.

Then set **Allowed HTTP Request Domains** to specific domains and enter `citeguild.com`. n8n will refuse to send this key anywhere else. When we pointed a credential restricted to another domain at CiteGuild, the node stopped with `Domain not allowed: This credential is restricted from accessing citeguild.com`.

Do not paste the key into a Code node or a workflow field. Exported workflows carry those values with them. They carry a credential's name and ID, but not its secret.

<h2 id="search-each-claim">Search once for every claim</h2>

The search works best on a full sentence that says something. "Postgres job queues" returns articles about the topic. "Moving a job queue into Postgres removes a class of lost retries" returns articles that might support or contradict that sentence.

Make your outline or drafting step return the claims that need a source, one item each, in a field named `claim`. In the download, a Code node named **Claims** stands in for that step:

```javascript
// Replace this node with the output of your own drafting step.
// Each claim is one full sentence from the draft.
const claims = [
  'Moving a job queue into Postgres removes a class of lost retries.',
  'Writing agents invent citations when nothing checks the link.',
];
return claims.map((claim, index) => ({ json: { claim_id: index + 1, claim } }));
```

Next, add an **MCP Client** node named **Search CiteGuild** with these settings:

| Setting | Value |
| --- | --- |
| Server Transport | HTTP Streamable |
| MCP Endpoint URL | `https://citeguild.com/mcp/` |
| Authentication | Bearer Auth, with the credential you just made |
| Tool | `search_member_articles` |
| Input Mode | JSON |

For the JSON input, use an expression:

```text
{{ JSON.stringify({ query: $json.claim, limit: 5, excluded_domains: ['example.com'] }) }}
```

Replace `example.com` with your own domain so your posts do not come back as sources for themselves. The search takes up to 20 excluded domains, a `limit` from 1 to 50, and an optional `language`. Building the input with `JSON.stringify` matters: a claim with a quotation mark in it would break JSON typed by hand.

The node searches once per item, so two claims make two searches. If your claims step returns nothing, n8n does not run the steps after it, and no draft is written. In our run, both finished in about 1.2 seconds. Each output item has the results under `structuredContent.results`. A Code node named **Candidates** puts each claim next to its results, in a single item. n8n runs a node once per item, so without this your model step would write one post per claim.

```javascript
// Collects every claim and its search results into one item,
// so the model step after this runs once for the whole post.
const claims = $('Claims').all();
const sources = $input.all().map((item, index) => {
  const claim = claims[item.pairedItem?.item ?? index].json.claim;
  const results = item.json.structuredContent?.results ?? [];
  return {
    claim,
    search_error: item.json.error ? (item.json.error.message ?? String(item.json.error)) : null,
    candidates: results.map((r) => ({
      title: r.title,
      url: r.canonical_url,
      excerpt: r.excerpt,
      relevance: r.relevance,
    })),
  };
});
return [{ json: { sources } }];
```

The `relevance` score ranks results against your query. It does not say the article is right, or that it supports the claim. Do not publish on a score alone.

<h2 id="draft">Draft from the candidates</h2>

Pass the output of **Candidates** to your model step, and have it return the finished Markdown in a field named `draft`. Add rules like these to your prompt:

```text
Each claim below comes with candidate articles from a source search.
- Link a candidate only if its excerpt supports the claim as written.
- Use the candidate's url exactly. Never write a URL that is not listed.
- If no candidate supports a claim, narrow the claim or remove it.
- Do not mention that a search was run.
```

An excerpt is at most 320 characters, which is enough to reject a candidate but often not enough to confirm one. For posts that matter, add an HTTP Request node that fetches the chosen pages, and give the model the passage instead of the excerpt.

In the download, a Code node named **Draft** stands in for the model. It writes one real link and one invented link, so your first run should fail at the next step. That is how you know the check works. Replace the node with your model step afterwards.

<h2 id="check-links">Stop the run when a link was never retrieved</h2>

Add a Code node named **Check links** after the draft and before anything that publishes:

```javascript
// Stops the run if a draft links to a page no search returned.
const ownDomains = ['example.com'];
const { sources } = $('Candidates').first().json;

const clean = (url) => url.split('#')[0].replace(/\/$/, '');
const retrieved = new Set(sources.flatMap((s) => s.candidates.map((c) => clean(c.url))));
const isOwn = (url) => {
  const host = url.match(/^https?:\/\/([a-z0-9.-]+)(?::\d+)?(?:[/?#]|$)/i)?.[1].toLowerCase();
  return ownDomains.some((d) => host === d || host?.endsWith(`.${d}`));
};

return $input.all().map((item) => {
  const { draft } = item.json;
  if (typeof draft !== 'string') throw new Error('No draft field to check.');
  const found = draft.match(/(?:https?:|(?<=\]\(|=["'])\/\/)[^\s<>()\[\]"'`]+/gi) ?? [];
  const links = [...new Set(found.map((url) => url.replace(/[.,;:!?*_]+$/, '')))];
  const unknown = links.filter((url) => !isOwn(url) && !retrieved.has(clean(url)));
  if (unknown.length > 0) {
    throw new Error(`Draft links to pages no search returned: ${unknown.join(', ')}`);
  }
  return { json: { draft, links_checked: links.length } };
});
```

Change `ownDomains` to your site so internal links pass. On the sample draft, the node stops with:

```text
Draft links to pages no search returned: https://example.org/not-retrieved
```

Three things to know before you rely on it:

1. **It compares addresses as text.** Tracking parameters, a different path or a URL with parentheses in it will fail the check, even when the page is real. That is the safe direction, but expect to add exceptions.
2. **It only knows what CiteGuild returned.** If your workflow also uses web search, add those URLs to `retrieved`. Otherwise every web source is rejected.
3. **It proves retrieval, not support.** A real article can still be the wrong source for a sentence. Our [citation check](/blog/stop-ai-inventing-citations) goes further and compares a quoted passage with the live page.

If you rewrite the node, note that the `URL` class is not available in the Code node on the version we tested. Our first version used `new URL()` and failed with `URL is not defined`, which is why the code above uses a pattern.

<h2 id="ai-agent">If you want an AI Agent to do the searching</h2>

An agent suits open-ended research, where the next search depends on what the last one found. Attach an **MCP Client Tool** node to the agent's tools:

- Name the node `CiteGuild`. n8n puts the node name in front of the tool name, so the model sees `CiteGuild_search_member_articles`.
- Use the same endpoint, transport and credential as above.
- Set **Tools to Include** to **Selected** and pick `search_member_articles`. The default, **All**, also gives the model `get_user_info`, which a writing agent does not need.

Then turn on **Return Intermediate Steps** in the agent's options, and put a Code node after it that fails when no search ran:

```javascript
const { output, intermediateSteps } = $input.first().json;
const searches = (intermediateSteps ?? []).filter(
  (step) => step.action.tool === 'CiteGuild_search_member_articles',
);
if (searches.length === 0) {
  throw new Error('The agent finished without searching CiteGuild.');
}
return [{ json: { draft: output, searches: searches.length } }];
```

We ran this against both stand-in models. It passed the one that searched, and stopped the one that did not. It does not check links, so an agent can search once and still invent a URL. For a workflow that publishes on its own, the fixed steps above are the stronger setup.

<h2 id="errors">Errors and scheduled runs</h2>

These are the failures we reproduced on the MCP Client node:

| What went wrong | What n8n reports | What to do |
| --- | --- | --- |
| Wrong or revoked key | `Could not connect to your MCP server. Authentication failed.` | Paste the current key into the credential. Rotating a key revokes the old one at once. |
| Credential locked to another domain | `Domain not allowed: This credential is restricted from accessing citeguild.com` | Add `citeguild.com` to the credential's allowed domains. |
| A `limit` above 50 | `Input should be less than or equal to 50` | Use a value from 1 to 50. |

The download retries a failed search once after five seconds. That helps with a dropped connection and does nothing for a bad key.

Leave the search node's **On Error** setting at **Stop Workflow**. If you change it to continue, a failed search and a search with no matches both give the model an empty list of candidates. **Candidates** keeps the message in `search_error` so you can tell them apart, but you would have to act on it yourself.

Before you put the workflow on a schedule, set an error workflow in **Workflow Settings**. n8n runs it when an execution fails, so it can message you when a draft is blocked. The error workflow must start with an Error Trigger node.

<h2 id="when-to-skip">When to skip this step</h2>

1. **The post rests on statistics or research.** Link the original publisher or the study. A member article that repeats a number is not its source.
2. **The topic is this week's news.** CiteGuild knows only articles its members have published and it has indexed. Use web search and cite the original.
3. **The post makes no claims that need outside support.** A changelog or a product update does not need decorative links. Our [link policy for writing agents](/blog/outbound-links-ai-writing) covers when a sentence needs one.
4. **You do not have an account yet.** Searching needs an active member account. The link check is still worth adding to whatever search you use now. Our [comparison of source MCP servers](/blog/mcp-servers-for-finding-sources#open-web) lists options that work without CiteGuild.

Using a coding agent instead of n8n? There are guides for [Claude Code](/blog/claude-code-blog-sources), [Codex](/blog/codex-writing-sources), [OpenClaw](/blog/openclaw-writing-sources) and [Hermes Agent](/blog/hermes-agent-writing-sources).

<h2 id="questions">Questions</h2>

### Should I use the MCP Client node or the MCP Client Tool node in n8n?

Use the MCP Client node when a step must happen on every run, such as searching for a source for each claim. Use the MCP Client Tool node when an AI Agent should decide whether and when to call the tool. The agent can skip the call, and n8n still marks the run as successful.

### How do I connect n8n to an MCP server that needs an API key?

Set **Authentication** to **Bearer Auth** on the MCP Client or MCP Client Tool node and create a Bearer Auth credential with the key as the token. Choose HTTP Streamable as the server transport unless the server only supports Server Sent Events, which n8n labels deprecated.

### How do I stop an n8n AI agent from making up links?

Do not rely on the prompt alone. Keep the list of URLs your search steps returned, compare it with every link in the draft in a Code node, and throw an error when a link is not on the list. That proves the page was retrieved, not that it supports the sentence, so a person or a second check still has to read it.

### Does this work on n8n Cloud?

The workflow uses only built-in nodes: Manual Trigger, Code and MCP Client. We tested it on self-hosted n8n 2.50.18, not on n8n Cloud.

### Does citing a CiteGuild result earn a backlink or require one?

No. A result is a candidate for the writer to judge. CiteGuild does not require, buy or guarantee links, and citing a member article creates no obligation in either direction.

## Sources

- n8n, [MCP Client node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-langchain.mcpclient), checked December 23, 2026.
- n8n, [MCP Client Tool node](https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolmcp), checked December 23, 2026.
- n8n, [Bearer auth credentials](https://docs.n8n.io/integrations/builtin/credentials/httprequest#using-bearer-auth), checked December 23, 2026.
- n8n, [Handle errors gracefully](https://docs.n8n.io/build/flow-logic/handle-errors-gracefully), checked December 23, 2026.
- CiteGuild, [hosted MCP and authentication contract](https://github.com/LVTD-LLC/citeguild/blob/f42c94b923b8e60da0c7dfa43f51497a5a43634f/apps/pages/content/docs/features/mcp.md).
