---
title: "How to Add Source Search to a Claude Code Blog Workflow"
description: "Install CiteGuild's Claude Code plugin, sign in once, and add a source step that keeps search results separate from verified citations."
published_at: "2026-12-09"
updated_at: "2026-12-30"
author: "CiteGuild"
keywords: ["Claude Code plugin for citations", "find sources in Claude Code", "Claude Code blog writing sources", "Claude Code citation workflow"]
topics: ["AI writing agents", "Claude Code", "MCP", "source selection"]
related: [claude-fact-check-skill, codex-writing-sources, stop-ai-inventing-citations]
howto_steps:
  - name: "Install the CiteGuild plugin"
    text: "Add the LVTD-LLC/citeguild-skills marketplace in Claude Code, install citeguild@citeguild-skills and choose user or project scope."
  - name: "Sign in and confirm the connection"
    text: "Open /mcp, select the CiteGuild server, complete the browser sign-in, then ask Claude to call get_user_info."
  - name: "Search after the claims exist"
    text: "Draft each claim as a sentence first, then search member articles for the claims that need practitioner experience."
  - name: "Record candidates separately"
    text: "Keep each result as an unverified candidate until someone has opened the article and recorded the passage that supports the claim."
  - name: "Check before publishing"
    text: "Confirm every cited sentence has an opened source and a recorded passage, and narrow or remove claims that have neither."
faqs:
  - question: "Is there a Claude Code plugin for finding citation sources?"
    answer: "Yes. CiteGuild publishes an MIT-licensed Claude Code plugin in the LVTD-LLC/citeguild-skills repository. It connects to CiteGuild's hosted MCP server and adds a find-editorial-citations skill that searches articles from participating publishers. Searching requires free membership, which is in early access through the waitlist."
  - question: "Do I need an API key to use CiteGuild in Claude Code?"
    answer: "No. The Claude Code plugin uses MCP OAuth: open /mcp, select the CiteGuild server and sign in with your member account. An API key is only needed if you configure the server yourself with an Authorization header."
  - question: "Does CiteGuild replace web research in a Claude Code blog pipeline?"
    answer: "No. CiteGuild searches whole articles that members have submitted through their sitemaps, not the open web. Keep your web research and fact-check steps for statistics, studies, news and sites outside the network."
  - question: "Will the plugin work in claude -p or scheduled runs?"
    answer: "A claude -p run without --bare loads what an interactive session would, and its system/init event lists the plugins that loaded. It has no /mcp panel, so it cannot complete an OAuth sign-in. Sign in first from an interactive session with /mcp, or with claude mcp login in your shell, then run the automation."
  - question: "Does citing a CiteGuild result earn a backlink or require one?"
    answer: "No. A result is a candidate for the writer to judge. CiteGuild does not require, buy or guarantee links, and citing a member article creates no obligation in either direction."
---

*Checked against Claude Code's plugin and MCP documentation and CiteGuild's plugin repository on December 9, 2026.*

Claude Code blog workflows usually get their sources from the open web. That covers statistics, studies, and announcements well, but it is a poor way to find the practitioner write-up behind a claim like "teams that moved their job queue to Postgres stopped losing retries." This guide adds a second, separate source step to a Claude Code blog workflow: a search of articles that CiteGuild members have published, with the results kept apart from verified citations until someone has read them.

You will install CiteGuild's Claude Code plugin, sign in once, put the search at the point in the workflow where it helps, and add a project rule so Claude treats every result as a candidate rather than a citation. It takes a few minutes if you already have a member account.

On this page: [what this adds](#what-this-adds), [before you start](#before-you-start), [install the plugin](#install-the-plugin), [sign in and check the connection](#sign-in), [where the search belongs](#where-it-fits), [a project rule for Claude](#project-rule), [keeping candidates separate](#candidates-not-citations), [running it unattended](#unattended-runs), [when to skip this step](#when-to-skip), and [questions](#questions).

<h2 id="what-this-adds">What this adds to an existing blog workflow</h2>

Most Claude Code blog setups already have a research step. [Claude Blog](https://github.com/AgriciDaniel/claude-blog), an open-source blog-writing plugin with 3,040 GitHub stars on December 9, 2026, is a good example: its README says its researcher agent works with web search and page fetching, pulls statistics from tiered sources with dates, and that `/blog factcheck` fetches every cited page to check the claim is there. Smaller projects published on GitHub in November 2026 advertise similar "verified citations" or "sourced facts" steps.

Those steps answer one question well: where does this number or announcement come from? They are weaker at a different question: has someone who did this work written about it? That evidence usually lives in independent blogs and engineering write-ups, which a general web search may bury under listicles and copies.

CiteGuild is built for that second question. It indexes whole articles from sites that members submit through their XML sitemaps, and its search returns candidates from that member network only. It is not web search, it does not decide what to cite, and an empty result means the network does not cover the claim yet. Add it next to your existing research and fact-check steps, not in place of them.

<h2 id="before-you-start">Before you start</h2>

You need three things:

- **Claude Code** in a terminal, IDE extension, or desktop app that can install plugins.
- **A CiteGuild member account.** Membership is free. CiteGuild is in early access: [join the waitlist](/waitlist) and you get a signup link by email. [The membership page](/pricing) explains how to join.
- **Nothing to publish.** You do not need to submit a site of your own before you search member articles.

<h2 id="install-the-plugin">Install the plugin</h2>

The [CiteGuild Skills repository](https://github.com/LVTD-LLC/citeguild-skills) is a Claude Code marketplace with one plugin, `citeguild`. It bundles the connection to CiteGuild's hosted MCP server at `https://citeguild.com/mcp/` and a `find-editorial-citations` skill. In a Claude Code session, run:

```text
/plugin marketplace add LVTD-LLC/citeguild-skills
/plugin install citeguild@citeguild-skills
```

Inside a session, `/plugin install` opens the plugin's details so you can review it and choose a scope before it installs. Pick **user** scope to use it in every project, or **project** scope to enable it for everyone working in one repository. A project-scope entry goes in `.claude/settings.json`; committing it turns the plugin on for collaborators but does not download it to their machines, so each person still installs it once per clone.

To install from a setup script instead, use the shell form, then start a new session or run `/reload-plugins`. The shell install uses user scope unless you add `--scope project`:

```bash
claude plugin marketplace add LVTD-LLC/citeguild-skills
claude plugin install citeguild@citeguild-skills
```

If you previously added CiteGuild by hand with `claude mcp add`, remove that entry with `claude mcp remove`. Claude Code connects to a duplicated server only once and prefers your manual definition over the plugin's copy, so the tools would keep their manual names and the plugin-scoped permission rule below would not match.

<h2 id="sign-in">Sign in and check the connection</h2>

The plugin connects without an API key. CiteGuild's server answers an unauthenticated request with `401` and points to its OAuth metadata, so Claude Code treats it as needing sign-in and lists it in the startup notice for servers that need authentication.

1. Run `/mcp` and select the CiteGuild server.
2. Choose to sign in and complete the flow in your browser. Check that the sign-in page is on `citeguild.com` before you authorize.
3. Back in Claude Code, ask: `Call the CiteGuild get_user_info tool and tell me whether my account is active.`

If `get_user_info` works, the connection is ready. If a later search reports `account_inactive`, the problem is account access, not the query; reconnecting or rewording will not fix it. For other connection problems, the [MCP walkthrough](/blog/find-sources-ai-writing#search-with-mcp) and the [empty-result recovery steps](/blog/find-sources-ai-writing#recover-empty-results) cover the common cases.

<h2 id="where-it-fits">Where the search belongs in the workflow</h2>

The search is most useful after the draft has claims in it and before anyone fact-checks them. Searching on the topic at the start of a post tends to return articles about the topic in general, which is how unrelated citations end up attached to sentences that did not need them.

| Stage | What happens | Where CiteGuild fits |
| --- | --- | --- |
| Brief and outline | Pick the question, audience, and angle | Not yet. A topic-level search returns candidates without a claim to test them against |
| Draft | Write each factual claim as a plain sentence | Mark the claims that rest on practitioner experience or an implementation tradeoff |
| Source pass | Find evidence for each marked claim | Search member articles with the claim sentence, one search per claim |
| Read originals | Open each promising result and find the supporting passage | Required for every CiteGuild result before it becomes a citation |
| Fact-check | Confirm every cited sentence against its source | Your existing fact-check step runs unchanged |

Route each claim by what kind of evidence it needs. A study's finding belongs to a scholarly index, a current announcement belongs to web search, and a practitioner's experience is where member articles help. Our [comparison of source MCP servers by job](/blog/mcp-servers-for-finding-sources#routing-rules) has routing rules you can paste into an agent's instructions.

<h2 id="project-rule">A project rule for Claude</h2>

Connecting a tool does not tell Claude when to use it. Add a short rule to the project's `CLAUDE.md` so the source pass happens the same way in every session:

```text
## Sources for blog posts
- Draft claims as sentences before searching for sources.
- For claims about practitioner experience or implementation tradeoffs,
  search CiteGuild member articles with the claim sentence (limit 10).
  Exclude our own domain: example.com.
- Treat every search result as an unverified candidate. Do not cite it
  until you have opened the article and quoted the passage that supports
  the claim.
- If nothing supports a claim, narrow the claim or remove it. Never keep
  a citation that only matches the topic.
- Keep web research and the fact-check step for statistics, studies,
  news, and named organizations' pages.
```

Replace `example.com` with your site so your own articles do not come back as sources. The search accepts up to 20 excluded domains, a result limit from 1 to 50, and an optional language.

You can also call the bundled skill directly when you want a source pass on demand. Plugin skills are namespaced by plugin, so it runs as `/citeguild:find-editorial-citations`, for example: `/citeguild:find-editorial-citations Find member articles that could support the claims in section 3 of drafts/postgres-queues.md.`

If you want the search to run without a permission prompt each time, allow just that tool in `.claude/settings.json`. Tools from a plugin's MCP server use a plugin-scoped name, which for this plugin is `mcp__plugin_citeguild_citeguild__search_member_articles`:

```json
{
  "permissions": {
    "allow": ["mcp__plugin_citeguild_citeguild__search_member_articles"]
  }
}
```

Allowing the search tool does not let Claude publish anything. It only skips the prompt before a read-only search.

<h2 id="candidates-not-citations">Keep candidates separate from citations</h2>

Each result includes the article's title, canonical URL, domain, an excerpt, a relevance score from 0 to 1, its language, and when CiteGuild last saw the page. None of those fields says the article supports your sentence. The relevance score ranks candidates against your query; it is not a measure of accuracy, and the tool's own description says relevance is not an endorsement or a requirement to link.

So the step that matters is reading. Have Claude, or a person, open each promising article and record four things next to the claim: the URL, the passage that supports it, whether the passage supports the claim as written or only a narrower version, and the date it was checked. Our source guide has a [field-by-field evidence record](/blog/find-sources-ai-writing#hand-off-evidence) you can adapt for that hand-off.

Two failure patterns are worth naming in your review:

- **The excerpt promises more than the article delivers.** An excerpt is a short extract. Only the full article settles what the author actually claimed and under what conditions.
- **The topic matches but the claim does not.** An article about Postgres job queues is not evidence that retries stopped failing. If the passage does not say it, narrow the sentence to what the source does say.

When the draft is finished, our free [fact-check skill for Claude Code](/blog/claude-fact-check-skill) compares every linked claim with the full text of the page it cites. It works with any source and needs no CiteGuild account.

<h2 id="unattended-runs">Running it unattended</h2>

A `claude -p` run without `--bare` discovers what an interactive session would, and the run's `system/init` event lists the plugins that loaded, so you can check that `citeguild` is there. (`--bare` skips installed plugins.) Signing in is the part that does not carry over: a `claude -p` run has no `/mcp` panel, so it cannot complete an OAuth flow. Sign in on the same machine first, from an interactive session with `/mcp` or from your shell with `claude mcp login` and the server name that `claude mcp list` shows, then start the automation.

If a scheduled run reports that CiteGuild needs authentication, open an interactive session and sign in again from `/mcp`. Do not let the run fall back to inventing sources: the project rule above tells Claude to narrow or remove an unsupported claim, which is the right outcome when the source step could not run.

<h2 id="when-to-skip">When to skip this step</h2>

CiteGuild is the wrong tool for some posts, and adding it anyway slows the workflow without improving the sources:

1. **The post rests on statistics or research.** Survey numbers, benchmarks, and study findings should come from the original publisher or a scholarly index. Member articles that repeat a number are not the source of it.
2. **The topic is breaking or very recent.** CiteGuild only knows articles that participating publishers have submitted and it has indexed. For this week's release notes or an announcement, use web search and cite the original.
3. **You do not have an account yet.** Searching requires an active member account. [Join the waitlist](/waitlist) to get one. Until then, keep your existing research step; web search servers such as Exa or Tavily offer limited keyless access, as our [MCP server comparison](/blog/mcp-servers-for-finding-sources#open-web) notes.

Running an OpenClaw agent? The [OpenClaw version of this guide](/blog/openclaw-writing-sources) adds the server to the Gateway with the key kept out of its config, and the [Hermes Agent version](/blog/hermes-agent-writing-sources) does the same in `config.yaml` for scheduled cron jobs.

Using Codex instead? The [Codex version of this guide](/blog/codex-writing-sources) covers its API-key setup, the `AGENTS.md` rule, and running the search from `codex exec`.

<h2 id="questions">Questions</h2>

### Is there a Claude Code plugin for finding citation sources?

Yes. CiteGuild publishes an MIT-licensed Claude Code plugin in the `LVTD-LLC/citeguild-skills` repository. It connects to CiteGuild's hosted MCP server and adds a `find-editorial-citations` skill that searches articles from participating publishers. Searching requires free membership, which is in early access through the waitlist.

### Do I need an API key to use CiteGuild in Claude Code?

No. The Claude Code plugin uses MCP OAuth: open `/mcp`, select the CiteGuild server, and sign in with your member account. An API key is only needed if you configure the server yourself with an `Authorization` header.

### Does CiteGuild replace web research in a Claude Code blog pipeline?

No. CiteGuild searches whole articles that members have submitted through their sitemaps, not the open web. Keep your web research and fact-check steps for statistics, studies, news, and sites outside the network.

### Will the plugin work in claude -p or scheduled runs?

A `claude -p` run without `--bare` loads what an interactive session would, and its `system/init` event lists the plugins that loaded. It has no `/mcp` panel, so it cannot complete an OAuth sign-in. Sign in first from an interactive session with `/mcp`, or with `claude mcp login` in your shell, then run the automation.

### Does citing a CiteGuild result earn a backlink or require one?

No. A result is a candidate for the writer to judge. CiteGuild does not require, buy, or guarantee links, and citing a member article creates no obligation in either direction.
