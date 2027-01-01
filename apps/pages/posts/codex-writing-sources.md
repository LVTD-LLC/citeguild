---
title: "How to Add Source Search to a Codex Writing Workflow"
description: "Install CiteGuild's Codex plugin, give it an API key without pasting it into chat, and add a member-article search for practitioner claims."
published_at: "2026-12-11"
updated_at: "2026-12-24"
author: "CiteGuild"
keywords: ["Codex plugin for citations", "find sources in Codex", "Codex blog writing sources", "Codex MCP citations"]
topics: ["AI writing agents", "Codex", "MCP", "source selection"]
related: [claude-code-blog-sources, mcp-servers-for-finding-sources, codex-file-citation]
howto_steps:
  - name: "Install the CiteGuild plugin"
    text: "Run codex plugin marketplace add LVTD-LLC/citeguild-skills, then codex plugin add citeguild@citeguild-skills, and start a new Codex session."
  - name: "Give Codex the API key"
    text: "Save your member API key as CITEGUILD_API_KEY in ~/.codex/.env, or let a trusted Codex session do it from the dashboard's Copy prompt."
  - name: "Check the connection"
    text: "Run codex mcp list to confirm the citeguild server uses CITEGUILD_API_KEY, then ask Codex to call get_user_info."
  - name: "Add a source rule to AGENTS.md"
    text: "Tell Codex to search member articles with the claim sentence, treat every result as an unverified candidate and narrow or remove unsupported claims."
  - name: "Check before publishing"
    text: "Confirm every cited sentence has an opened source and a recorded passage, and narrow or remove claims that have neither."
faqs:
  - question: "Is there a Codex plugin for finding citation sources?"
    answer: "Yes. CiteGuild publishes an MIT-licensed plugin in the LVTD-LLC/citeguild-skills repository that installs with codex plugin add citeguild@citeguild-skills. It connects to CiteGuild's hosted MCP server and adds a find-editorial-citations skill that searches articles from participating publishers. Searching requires free membership, which is in early access through the waitlist."
  - question: "Does the CiteGuild Codex plugin use OAuth or an API key?"
    answer: "An API key. The Codex plugin sends the value of the CITEGUILD_API_KEY environment variable as a bearer token. CiteGuild's Claude Code plugin uses OAuth sign-in instead."
  - question: "Where should I put the CiteGuild API key for Codex?"
    answer: "In ~/.codex/.env as CITEGUILD_API_KEY, or in the environment of the shell that starts Codex. Keep it out of config.toml, AGENTS.md, URLs and anything you commit. The desktop app and IDE extension may not inherit shell variables, so the .env file is the dependable choice."
  - question: "Can codex exec search CiteGuild in a scheduled job?"
    answer: "Yes, if Codex itself is signed in and CITEGUILD_API_KEY is available to the run. Because the plugin authenticates with the key rather than a browser sign-in, there is no OAuth step to complete before the job runs. Run the command once by hand first. CiteGuild marks its tools as read-only, so Codex's default approval mode runs them without asking, but in a non-interactive run a tool call that still needs a new approval fails instead of waiting."
  - question: "Does citing a CiteGuild result earn a backlink or require one?"
    answer: "No. A result is a candidate for the writer to judge. CiteGuild does not require, buy or guarantee links, and citing a member article creates no obligation in either direction."
---

*Checked against OpenAI's Codex MCP, plugin and configuration documentation, CiteGuild's plugin repository, and a clean Codex CLI 0.169.1 install on December 11, 2026.*

Codex writing workflows usually get their sources from web search. A Tavily or Exa plugin covers documentation, announcements, and statistics well. It is a poor way to find the practitioner write-up behind a claim like "teams that moved their job queue to Postgres stopped losing retries." This guide adds a second, separate source step to a Codex writing workflow: a search of articles that CiteGuild members have published, with the results kept apart from verified citations until someone has read them.

You will install CiteGuild's Codex plugin, give it an API key without putting the key in a config file or a chat, put the search at the point in the workflow where it helps, and add an `AGENTS.md` rule so Codex treats every result as a candidate rather than a citation. It takes a few minutes if you already have a member account.

On this page: [what this adds](#what-this-adds), [before you start](#before-you-start), [install the plugin](#install-the-plugin), [give Codex the API key](#api-key), [check the connection](#check-the-connection), [route claims to the right tool](#route-claims), [an AGENTS.md rule](#agents-md-rule), [running it with codex exec](#codex-exec), [when to skip this step](#when-to-skip), and [questions](#questions).

<h2 id="what-this-adds">What this adds to an existing Codex workflow</h2>

People do write with Codex, not only code. [Writers' Room](https://github.com/tejalogs/writers-room), an open-source agent skill first published on GitHub on November 13, 2026, lists Codex among the clients it runs in. It keeps a claims table with a source and a date for every fact, and it leaves a `[NEEDS SOURCE]` marker in the draft instead of inventing one. That marker is the useful part: it names a claim that still needs evidence.

Web search fills many of those gaps. Tavily's documentation shows how to add its hosted MCP server to the Codex CLI, and Exa ships a plugin for Codex and ChatGPT. Both are built to answer one question well: where does this fact, number, or announcement come from?

They are weaker at a different question: has someone who did this work written about it? That evidence usually lives in independent blogs and engineering write-ups, which general web search may bury under listicles and copies. CiteGuild is built for that second question. It indexes whole articles from sites that members submit through their XML sitemaps, and its search returns candidates from that member network only. It is not web search, it does not decide what to cite, and an empty result means the network does not cover the claim yet. Add it next to your web research and fact-check steps, not in place of them.

<h2 id="before-you-start">Before you start</h2>

You need three things:

- **Codex** in the CLI, the IDE extension, or the ChatGPT desktop app. They read the same Codex configuration in `~/.codex` by default, so one setup normally covers all three on the computer where Codex runs.
- **A CiteGuild member account.** Membership is free. CiteGuild is in early access: [join the waitlist](/waitlist) and you get a signup link by email. [The membership page](/pricing) explains how to join.
- **Access to your CiteGuild API key.** The **Copy prompt** action in your member [dashboard](/home) includes it, and **Settings** can generate a key or rotate the existing one. You do not need to submit a site of your own before you search member articles.

<h2 id="install-the-plugin">Install the plugin</h2>

The [CiteGuild Skills repository](https://github.com/LVTD-LLC/citeguild-skills) is a Codex plugin marketplace with one plugin, `citeguild`. It bundles the connection to CiteGuild's hosted MCP server at `https://citeguild.com/mcp/` and a `find-editorial-citations` skill. From a terminal:

```bash
codex plugin marketplace add LVTD-LLC/citeguild-skills
codex plugin add citeguild@citeguild-skills
codex plugin list --json
```

In the `codex plugin list --json` output, the `citeguild@citeguild-skills` entry should show `"installed": true` and `"enabled": true`. If it is disabled, enable it from `/plugins` in a Codex session. Then start a new session: skills and plugin tools load in sessions that start after the install.

If you previously added CiteGuild by hand as an `[mcp_servers.citeguild]` table in `config.toml`, remove that entry. The plugin already provides the server, and keeping both leaves you with two definitions to maintain and two places a key could end up.

<h2 id="api-key">Give Codex the API key</h2>

This is where Codex differs from Claude Code. CiteGuild's Claude Code plugin signs in with OAuth in the browser. The Codex plugin authenticates with an API key instead: its bundled server definition names `CITEGUILD_API_KEY` as the environment variable that holds the bearer token. Codex reads the variable and sends it in the `Authorization` header. The key itself never goes in the plugin or your config.

There are two ways to get the key into that variable.

| Route | What happens | What Codex sees |
| --- | --- | --- |
| Copy prompt | Paste the dashboard's **Copy prompt** text into a trusted Codex session. The prompt points Codex to the plugin repository, whose instructions tell it to install the plugin and save the key as `CITEGUILD_API_KEY` in `~/.codex/.env` | The key appears in that conversation |
| By hand | Add one line to `~/.codex/.env` yourself, then restart Codex | Only the variable name, never the value |

The copied prompt is the quicker route, and it is what the dashboard is designed for. Its trade-off is that the key becomes part of that Codex conversation, which Codex saves in its local session files. Use it only in a session you trust, not in a shared or logged one, and rotate the key if that transcript is ever shared.

Copy prompt normally reuses your current key. If the account has no stored key it can recover, it generates a new one, which replaces the old key, so update `~/.codex/.env` as well.

To keep the key out of the transcript, get the key without going through Codex. The copied prompt ends with the key, so you can paste it into an unsaved local editor window instead of a chat, take the value, and discard the rest. Alternatively, **Settings** shows a newly generated or rotated key once; rotating replaces the key in every client that used the old one. Then add the line yourself:

```text
CITEGUILD_API_KEY=<your key from the CiteGuild dashboard>
```

On macOS and Linux, `chmod 600 ~/.codex/.env` keeps the file readable only by you. OpenAI's documentation recommends `~/.codex/.env` for values the desktop app and IDE extension need, because they may not inherit variables from your shell, and says to restart Codex after you edit it. If you only use the CLI, exporting `CITEGUILD_API_KEY` in the shell that starts Codex also works. Either way, keep the key out of `config.toml`, `AGENTS.md`, URLs, and anything you commit. CiteGuild does not accept keys in query strings.

If you rotate the key in CiteGuild's settings, the old value stops working immediately. Update `~/.codex/.env` and restart Codex.

<h2 id="check-the-connection">Check the connection</h2>

Run:

```bash
codex mcp list
```

On a clean Codex CLI 0.169.1 install with only this plugin, the output listed one server: `citeguild` at `https://citeguild.com/mcp/`, with `CITEGUILD_API_KEY` in the bearer token column, status `enabled`, and auth `Bearer token`. That confirms the plugin's server is configured. It does not show whether the key works.

For that, start a new session and ask: `Call the CiteGuild get_user_info tool and confirm it returns my account details.` Inside a session, `/mcp` also shows the connected servers.

- If `get_user_info` returns your account details, the key works and the connection is ready. Don't read the `has_active_subscription` field as account status: CiteGuild membership is free, so it is normally `false`.
- A `401` means the key is missing, wrong, or revoked, or the account behind it has been deactivated. Check that `CITEGUILD_API_KEY` is in `~/.codex/.env` without quotes or spaces you did not intend, then restart Codex.
- If a search fails with `account_inactive`, the problem is account access, not the query. A reworded search will not fix it.

For empty results and other first-search problems, the [MCP walkthrough](/blog/find-sources-ai-writing#search-with-mcp) and the [empty-result recovery steps](/blog/find-sources-ai-writing#recover-empty-results) cover the common cases.

<h2 id="route-claims">Route each claim to the right tool</h2>

The search is most useful after the draft has claims in it and before anyone fact-checks them. A topic-level search at the start of a piece returns articles about the topic in general, and that is how unrelated citations end up attached to sentences that did not need them. Write the claim as a sentence first, then decide what kind of evidence it needs.

| Claim in the draft | Evidence it needs | Tool in a Codex session |
| --- | --- | --- |
| "Version 5.2 changed the default isolation level" | The project's release notes or versioned docs | Web search such as Tavily or Exa, then the primary page |
| "A 2025 survey found most teams retry failed jobs" | The original study or dataset | A scholarly index or the publisher's own page |
| "Moving the queue into Postgres removed a class of lost retries" | A practitioner's write-up of doing it | CiteGuild member-article search with the claim sentence |
| "Our product supports this" | Your own documentation | Your repository, not an external source |

Only the third row is CiteGuild's job. For the first two, a member article that repeats a version number or a statistic is not its source. Our [comparison of source MCP servers by job](/blog/mcp-servers-for-finding-sources#routing-rules) has routing rules you can paste into an agent's instructions.

You can also call the bundled skill directly when you want a source pass on demand. Codex addresses a plugin's skill as `$plugin:skill`, so it runs as `$citeguild:find-editorial-citations`. For example: `Use $citeguild:find-editorial-citations to find member articles that could support the claims in section 3 of drafts/postgres-queues.md.`

<h2 id="agents-md-rule">An AGENTS.md rule for the source pass</h2>

Connecting a tool does not tell Codex when to use it. Codex loads `AGENTS.md` into context automatically. A global file in `~/.codex` sets your personal defaults and a repository file sets shared rules. Codex combines them, so guidance in the file closest to your working directory takes precedence when they conflict. Add a short section to the `AGENTS.md` of the repository where you write:

```text
## Sources for articles
- Draft claims as sentences before searching for sources.
- For claims about practitioner experience or implementation tradeoffs,
  search CiteGuild member articles with the claim sentence (limit 10).
  Exclude our own domain: example.com.
- Treat every search result as an unverified candidate. Do not cite it
  until you have opened the article and quoted the passage that supports
  the claim.
- If nothing supports a claim, narrow the claim or remove it. Never keep
  a citation that only matches the topic.
- Use web search and primary pages for versions, statistics, studies,
  news, and named organizations' pages.
```

Replace `example.com` with your site so your own articles do not come back as sources. The search accepts up to 20 excluded domains, a result limit from 1 to 50, and an optional language.

Each result includes the article's title, canonical URL, domain, an excerpt, a relevance score from 0 to 1, its language, and when CiteGuild last saw the page. None of those fields says the article supports your sentence. The relevance score ranks candidates against your query; it is not a measure of accuracy. So the step that matters is reading: open each promising article and record the URL, the passage that supports the claim, whether it supports the claim as written or only a narrower version, and the date you checked it. Our source guide has a [field-by-field evidence record](/blog/find-sources-ai-writing#hand-off-evidence) you can adapt.

<h2 id="codex-exec">Running it with codex exec</h2>

Because the plugin authenticates with an environment variable, a non-interactive `codex exec` run can search CiteGuild without a browser sign-in. That is the practical difference from OAuth-based setups, which need someone to sign in interactively before a scheduled job can use them. Two things still have to be true:

1. **Codex itself is signed in** for the account or API key that runs the job.
2. **`CITEGUILD_API_KEY` is available to the run**, either through `~/.codex/.env` on that machine or the job's environment.

A source pass on one draft can then run as a single command:

```bash
codex exec --ephemeral 'Use $citeguild:find-editorial-citations to find member articles for the claims marked [NEEDS SOURCE] in drafts/postgres-queues.md. List candidates with the passage you would check. Do not edit the draft.'
```

`--ephemeral` keeps the run from saving its session files to disk. Drop it if you want a record of what the agent searched.

If saved output contains `:codex-file-citation{path="…"}`, that is a file link that only Codex draws. The path usually points to a file on the machine that ran the job, so replace it before you publish. Our [codex-file-citation guide](/blog/codex-file-citation) has a script for that, and the guide to [AI citation codes](/blog/ai-citation-markers) covers the others.

Run the command once by hand before you schedule it. OpenAI's documentation notes that in non-interactive flows, an action that needs a new approval fails and the error is reported, rather than waiting for you. CiteGuild marks both of its tools, `get_user_info` and `search_member_articles`, as read-only. In [Codex's source](https://github.com/openai/codex/blob/91424c4884a2e1ce5772602d39444d7501ab3c74/codex-rs/core/src/mcp_tool_call.rs), checked December 13, 2026, the default `auto` approval mode and the `writes` mode both let read-only MCP tools run without a new approval, while `prompt` mode asks every time. Approval behavior for a plugin's tools is set in `config.toml` under `[plugins."citeguild@citeguild-skills".mcp_servers.citeguild]`, with `default_tools_approval_mode` or a per-tool `approval_mode`. If the first run still reports an approval error for `search_member_articles`, check that setting and any policy your organization applies, and change it deliberately rather than loosening approvals for everything.

If a scheduled run reports a `401`, check that the key was in its environment and is still current. Do not let the run fall back to inventing sources: the `AGENTS.md` rule above tells Codex to narrow or remove an unsupported claim, which is the right outcome when the source step could not run.

<h2 id="when-to-skip">When to skip this step</h2>

CiteGuild is the wrong tool for some pieces, and adding it anyway slows the workflow without improving the sources:

1. **The piece rests on statistics or research.** Survey numbers, benchmarks, and study findings should come from the original publisher or a scholarly index. Member articles that repeat a number are not the source of it.
2. **The topic is breaking or very recent.** CiteGuild only knows articles that participating publishers have submitted and it has indexed. For this week's release notes or an announcement, use web search and cite the original.
3. **You do not have an account yet.** Searching requires an active member account. [Join the waitlist](/waitlist) to get one. Until then, keep your existing research step. Tavily and Exa both offer limited access without an account, as our [MCP server comparison](/blog/mcp-servers-for-finding-sources#open-web) notes.

Running an OpenClaw agent? The [OpenClaw version of this guide](/blog/openclaw-writing-sources) adds the server to the Gateway with the key kept out of its config, and the [Hermes Agent version](/blog/hermes-agent-writing-sources) does the same in `config.yaml` for scheduled cron jobs.

Using Claude Code instead? The [Claude Code version of this guide](/blog/claude-code-blog-sources) covers the OAuth sign-in, the `CLAUDE.md` rule, and plugin-scoped permissions.

<h2 id="questions">Questions</h2>

### Is there a Codex plugin for finding citation sources?

Yes. CiteGuild publishes an MIT-licensed plugin in the `LVTD-LLC/citeguild-skills` repository that installs with `codex plugin add citeguild@citeguild-skills`. It connects to CiteGuild's hosted MCP server and adds a `find-editorial-citations` skill that searches articles from participating publishers. Searching requires free membership, which is in early access through the waitlist.

### Does the CiteGuild Codex plugin use OAuth or an API key?

An API key. The Codex plugin sends the value of the `CITEGUILD_API_KEY` environment variable as a bearer token. CiteGuild's Claude Code plugin uses OAuth sign-in instead.

### Where should I put the CiteGuild API key for Codex?

In `~/.codex/.env` as `CITEGUILD_API_KEY`, or in the environment of the shell that starts Codex. Keep it out of `config.toml`, `AGENTS.md`, URLs, and anything you commit. The desktop app and IDE extension may not inherit shell variables, so the `.env` file is the dependable choice.

### Can codex exec search CiteGuild in a scheduled job?

Yes, if Codex itself is signed in and `CITEGUILD_API_KEY` is available to the run. Because the plugin authenticates with the key rather than a browser sign-in, there is no OAuth step to complete before the job runs. Run the command once by hand first. CiteGuild marks its tools as read-only, so Codex's default approval mode runs them without asking, but in a non-interactive run a tool call that still needs a new approval fails instead of waiting.

### Does citing a CiteGuild result earn a backlink or require one?

No. A result is a candidate for the writer to judge. CiteGuild does not require, buy, or guarantee links, and citing a member article creates no obligation in either direction.
