---
title: "How to Add Source Search to an OpenClaw Writing Agent"
description: "Connect CiteGuild's MCP server to OpenClaw with an API key kept out of config, limit it to two tools, check it, and add a source rule to AGENTS.md."
published_at: "2026-12-20"
updated_at: "2026-12-21"
author: "CiteGuild"
keywords: ["openclaw mcp server", "openclaw add mcp server", "openclaw writing agent sources", "openclaw citations", "openclaw mcp api key header"]
topics: ["AI writing agents", "OpenClaw", "MCP", "source selection"]
related: [hermes-agent-writing-sources, restrict-ai-agent-web-search-domains, stop-ai-inventing-citations]
howto_steps:
  - name: "Put the API key in the Gateway's environment"
    text: "Add CITEGUILD_API_KEY to ~/.openclaw/.env or the environment of the service that runs the Gateway, never to openclaw.json."
  - name: "Add the CiteGuild server to mcp.servers"
    text: "Define a citeguild server with url https://citeguild.com/mcp/, transport streamable-http, an Authorization header of Bearer ${CITEGUILD_API_KEY}, and a tool filter that includes search_member_articles and get_user_info."
  - name: "Check the connection"
    text: "Run openclaw mcp doctor citeguild --probe and confirm it reports ok, then openclaw mcp probe citeguild --json and confirm it lists citeguild__search_member_articles and citeguild__get_user_info."
  - name: "Add a source rule to AGENTS.md"
    text: "Tell the agent to search member articles with the claim sentence, treat every result as an unverified candidate, and narrow or remove claims nothing supports."
  - name: "Run one search by hand before scheduling it"
    text: "Ask the agent to call get_user_info and then search one claim, so a scheduled job does not discover a missing key or a tool policy block on its first unattended run."
faqs:
  - question: "How do I add an MCP server to OpenClaw?"
    answer: "Add it under mcp.servers in the Gateway config, through Settings then MCP in the Control UI, or with openclaw mcp add. A remote server needs a url and a transport such as streamable-http. Then run openclaw mcp doctor with the server name and --probe, because saving a definition does not prove the server answers."
  - question: "How do I pass an API key to an MCP server in OpenClaw without putting it in the config?"
    answer: "Put the key in an environment variable the Gateway can read, such as CITEGUILD_API_KEY in ~/.openclaw/.env, and reference it in the header value as Bearer ${CITEGUILD_API_KEY}. OpenClaw substitutes the variable when it loads the config. In our test on OpenClaw 2026.12.8, openclaw mcp add rejected that header with a 401 during its pre-save check, while the same definition written to the config passed openclaw mcp doctor --probe."
  - question: "Should OpenClaw use CiteGuild's MCP server or the CLI?"
    answer: "Either works. The MCP server is the shorter route on a Gateway that already manages MCP servers: the Gateway owns the connection and the tools go through OpenClaw's tool policy. The citeguild CLI suits agents that work through a shell, but it needs the exec tool, a Go toolchain to install, and the key in the shell environment of every run."
  - question: "Can a scheduled OpenClaw job search CiteGuild?"
    answer: "Yes, with the API-key setup. The key is read from the Gateway's environment, so no one has to sign in before the job runs. With OAuth, OpenClaw withholds the server's tools until someone has signed in, so a job could start without them. Run the search once by hand before you schedule it."
  - question: "Does citing a CiteGuild result earn a backlink or require one?"
    answer: "No. A result is a candidate for the writer to judge. CiteGuild does not require, buy or guarantee links, and citing a member article creates no obligation in either direction."
---

*Tested on December 20, 2026, against OpenClaw 2026.12.8 and CiteGuild's hosted MCP server, using OpenClaw's MCP, configuration and workspace documentation as published that day.*

An OpenClaw agent that writes articles usually gets its sources from a web search tool. That works for documentation, release notes and statistics. It is a poor way to find the practitioner write-up behind a claim like "moving the job queue into Postgres removed a class of lost retries", which is the kind of sentence that ends up uncited or cited to a page that only matches the topic.

This guide connects OpenClaw to CiteGuild's member-article search as a separate source step. You will put the API key where the Gateway reads it rather than in `openclaw.json`, add the server with a tool filter, check it with OpenClaw's own diagnostics, and add an `AGENTS.md` rule so the agent treats every result as a candidate rather than a citation. CiteGuild's own editorial agent searches member articles through OpenClaw's MCP client.

On this page: [what this adds](#what-this-adds), [before you start](#before-you-start), [store the key](#store-the-key), [add the server](#add-the-server), [check the connection](#check-the-connection), [an AGENTS.md rule](#agents-md-rule), [scheduled jobs](#scheduled-jobs), [the CLI alternative](#cli-alternative), [when to skip this step](#when-to-skip), and [questions](#questions).

<h2 id="what-this-adds">What this adds to an OpenClaw writing agent</h2>

OpenClaw connects to Model Context Protocol servers from its Gateway. Server definitions live under `mcp.servers` in the config, and the tools a server exposes go through the same tool-profile and tool-policy controls as OpenClaw's built-in tools. Connecting a server does not bypass that policy.

CiteGuild runs a hosted MCP server at `https://citeguild.com/mcp/`. A writing agent needs two of its tools. `search_member_articles` searches whole articles that members have submitted through their XML sitemaps. `get_user_info` confirms which account the connection uses. CiteGuild is not web search: it returns candidates from its member network only, it does not decide what to cite, and an empty result means the network does not cover the claim yet. Keep your web search and fact-check steps. This adds a different kind of evidence next to them.

<h2 id="before-you-start">Before you start</h2>

You need:

- **An OpenClaw Gateway you administer.** Adding an MCP server changes Gateway config, so it needs operator access.
- **A CiteGuild member account.** Membership is free. CiteGuild is in early access: [join the waitlist](/waitlist) and you get a signup link by email. [The membership page](/pricing) explains how to join. You do not need to submit a site of your own before you search.
- **A CiteGuild API key.** Open **Settings** in your [dashboard](/home) to generate one. A new or rotated key is shown once, and rotating revokes the previous key immediately.

<h2 id="store-the-key">Put the API key where the Gateway reads it</h2>

CiteGuild accepts an API key as `Authorization: Bearer <key>` or `X-API-Key: <key>` on the MCP endpoint. It does not accept keys in query strings, so never put the key in the server URL.

OpenClaw's documentation is direct about the config itself: keep credentials out of config literals. `openclaw mcp doctor` warns when a sensitive-looking header contains a literal value. The pattern that avoids both problems is an environment variable plus a reference in the config.

If the Gateway runs as a service, it does not inherit your shell's environment. OpenClaw reads a global fallback file at `~/.openclaw/.env` (under `$OPENCLAW_STATE_DIR` if you set one), and that file does not override variables the process already has. Add one line:

```text
CITEGUILD_API_KEY=<your key from CiteGuild settings>
```

Then `chmod 600 ~/.openclaw/.env` so only your user can read it, and restart the Gateway so the service picks it up. If you manage the service environment some other way, such as a container's environment or a secrets manager that writes the variable, put it there instead. What matters is that the process running the Gateway has `CITEGUILD_API_KEY` set.

Do not paste the key into a chat with the agent to "set it up for you". The value then sits in that session's transcript.

<h2 id="add-the-server">Add the CiteGuild server</h2>

Add this entry to the Gateway config, `~/.openclaw/openclaw.json` by default. If your config already has an `mcp.servers` block, add `citeguild` inside it rather than creating a second block:

```json
{
  "mcp": {
    "servers": {
      "citeguild": {
        "url": "https://citeguild.com/mcp/",
        "transport": "streamable-http",
        "headers": {
          "Authorization": "Bearer ${CITEGUILD_API_KEY}"
        },
        "toolFilter": {
          "include": ["search_member_articles", "get_user_info"]
        }
      }
    }
  }
}
```

OpenClaw's config file is JSON5, so this plain JSON works as is, and it is the exact definition we tested.

Three details matter:

1. **Keep the trailing slash** in `https://citeguild.com/mcp/`. It is the complete server address.
2. **`transport: "streamable-http"` is required.** OpenClaw treats a remote server without a `transport` field as legacy SSE.
3. **`${CITEGUILD_API_KEY}` is resolved by OpenClaw**, not by a shell. OpenClaw substitutes `${VAR}` references in any config string when it loads the config. A missing or empty variable stays visibly unresolved and logs a warning, which is how a missing key shows up.

The tool filter lists the two tools a writing agent needs. Listing them explicitly means the server's other tools, and any CiteGuild adds later, do not reach your agents until you decide to include them.

You can also add the server from the Control UI under **Settings → MCP**, then use the scoped config editor on that page for the header and filter. The `openclaw mcp add` command has flags for all of this (`--url`, `--transport`, `--header`, `--include`), but it checks the server before saving. In our test on OpenClaw 2026.12.8, it sent the header without substituting `${CITEGUILD_API_KEY}`. CiteGuild rejected the check with a `401`, and the command reported that the configuration was not saved. The same definition written to the config file passed every check below. If you prefer the command, putting the literal key in `--header` would pass the check but writes the key into the config, which is the thing this setup avoids.

If the Gateway already has a CiteGuild connection, for example from an earlier setup or a bundled plugin, keep one definition. Two servers for the same account give you two places to update a key and two sets of tools for the agent to choose between.

<h2 id="check-the-connection">Check the connection</h2>

Saving a definition proves nothing about reachability. Run:

```bash
openclaw mcp doctor citeguild --probe
```

Doctor validates the saved definition, then opens a live connection. On our test Gateway it printed `citeguild: ok`. Then list what the server actually exposes:

```bash
openclaw mcp probe citeguild --json
```

The `tools` array should contain exactly two entries:

```json
"tools": [
  "citeguild__get_user_info",
  "citeguild__search_member_articles"
]
```

OpenClaw prefixes MCP tools with the server name, so your agent sees them as `citeguild__search_member_articles` and `citeguild__get_user_info`. If doctor connects but a tool is missing, check the `toolFilter.include` list for a typo.

Then confirm the key from inside a session. Ask the agent: `Call the CiteGuild get_user_info tool and tell me which account it returns.`

- **Account details come back:** the connection is ready. Don't read the `has_active_subscription` field as account status. Membership is free, so it is normally `false`.
- **A `401` or an authentication error:** the key is missing, wrong or revoked, or the account behind it is inactive. Check that the variable is set in the Gateway's environment, not just your shell, and restart the Gateway after changing `~/.openclaw/.env`.
- **The agent says it has no CiteGuild tool:** check the session's tool policy and tool access. On Gateways that defer MCP tools behind Tool Search, the agent has to discover the tool first, so name it in the request.
- **A search fails with `account_inactive`:** the problem is account access, not the query. A reworded search will not fix it.

<h2 id="agents-md-rule">An AGENTS.md rule for the source pass</h2>

Connecting a tool does not tell the agent when to use it. OpenClaw loads `AGENTS.md` from the agent's workspace at the start of every session, and its documentation describes it as the place for rules and priorities. Add a short section to the workspace `AGENTS.md` of the agent that writes:

```text
## Sources for articles
- Draft claims as sentences before searching for sources.
- For claims about practitioner experience or implementation tradeoffs,
  call citeguild__search_member_articles with the claim sentence
  (limit 10). Exclude our own domain: example.com.
- Treat every search result as an unverified candidate. Do not cite it
  until you have opened the article and quoted the passage that supports
  the claim.
- If nothing supports a claim, narrow the claim or remove it. Never keep
  a citation that only matches the topic.
- Use web search and primary pages for versions, statistics, studies,
  news, and named organizations' pages.
- If the CiteGuild tool is unavailable, say so in the run output and
  continue without it. Never invent a source to fill the gap.
```

Replace `example.com` with your site so your own articles do not come back as sources. The search accepts up to 20 excluded domains, a result limit from 1 to 50, and an optional language. If you also restrict which domains the agent's web search may return, our [domain-filter guide](/blog/restrict-ai-agent-web-search-domains#where-citeguild-fits) covers how CiteGuild's exclusions differ from an allow list.

The rule puts the search after the draft has claims in it. A topic-level search at the start of a piece returns articles about the topic in general, and that is how unrelated citations get attached to sentences that did not need them.

| Claim in the draft | Evidence it needs | Tool for an OpenClaw agent |
| --- | --- | --- |
| "Version 5.2 changed the default isolation level" | The project's release notes or versioned docs | Web search, then the primary page |
| "A 2025 survey found most teams retry failed jobs" | The original study or dataset | A scholarly index or the publisher's own page |
| "Moving the queue into Postgres removed a class of lost retries" | A practitioner's write-up of doing it | `citeguild__search_member_articles` with the claim sentence |
| "Our product supports this" | Your own documentation | Your repository, not an external source |

Only the third row is CiteGuild's job. A member article that repeats a version number or a statistic is not its source. Each result has a title, canonical URL, domain, excerpt, relevance score, language and a last-seen timestamp, and none of those fields says the article supports your sentence. The relevance score ranks candidates against the query; it is not a measure of accuracy. Our source guide has a [field-by-field evidence record](/blog/find-sources-ai-writing#hand-off-evidence) for what to keep once the agent has read a candidate, and our [citation check](/blog/stop-ai-inventing-citations) fails any link the agent never actually retrieved.

<h2 id="scheduled-jobs">Running the search from a scheduled job</h2>

This is where the API-key setup earns its place. The key comes from the Gateway's environment, so a scheduled job can search CiteGuild without anyone signing in first.

OAuth works differently in OpenClaw. A server configured with `auth: "oauth"` uses credentials saved by `openclaw mcp login`, and until shared credentials are available, OpenClaw withholds that server's tools rather than failing the turn. After an authorization failure, it hides the server's tools until someone signs in again. Either way, an unattended job can start without the tools. CiteGuild's MCP server supports OAuth discovery and dynamic client registration, so the OAuth route should be possible, but we tested the API-key route on OpenClaw, not OAuth.

Before you schedule a job that depends on the search:

1. **Run the same prompt once by hand** in a session with the same agent and tool policy the job will use.
2. **Check that the job's agent can see the tools.** A per-agent or per-session tool policy can deny MCP tools that the Gateway has connected.
3. **Decide what happens when the search fails.** The `AGENTS.md` rule above tells the agent to report it and continue without the source, which is the right outcome. A job that silently drops the step and keeps the claim is how invented citations reach a published post.

If a run reports a `401`, check that `CITEGUILD_API_KEY` is still current. Rotating the key in CiteGuild revokes the old value immediately, so update `~/.openclaw/.env` and restart the Gateway after any rotation.

<h2 id="cli-alternative">The CLI alternative</h2>

CiteGuild also ships a `citeguild` command for agents that work through a shell. It uses the same v1 search contract and prints stable JSON with `citeguild search --json`. In OpenClaw, that means the agent calls it through the exec tool. The trade-offs compared with MCP:

| | MCP server | `citeguild` CLI |
| --- | --- | --- |
| Who holds the connection | The Gateway | Each exec call |
| Where the key lives | The Gateway's environment | The shell environment of every exec run |
| Install | Config entry only | A Go 1.25+ toolchain and `go install` |
| Tool policy | MCP tool policy and tool filter | Exec policy and approvals |

The CLI fits an agent that already does its work in a shell, or a host where you cannot change Gateway config. If you use it, set `CITEGUILD_API_BASE=https://citeguild.com/api` in that environment: the pinned build in the [CLI instructions](https://github.com/LVTD-LLC/citeguild/blob/f485233ba32c28fda10837e4ed6a1ae624ae4ae4/cli/README.md) still defaults to CiteGuild's former host.

<h2 id="when-to-skip">When to skip this step</h2>

CiteGuild is the wrong tool for some pieces, and adding it anyway slows the agent down without improving the sources:

1. **The piece rests on statistics or research.** Survey numbers, benchmarks and study findings should come from the original publisher or a scholarly index. A member article that repeats a number is not its source.
2. **The topic is breaking or very recent.** CiteGuild only knows articles that participating publishers have submitted and it has indexed. For this week's release or announcement, use web search and cite the original.
3. **You do not have an account yet.** Searching requires an active member account. [Join the waitlist](/waitlist) to get one. Until then, keep your existing research step. Our [comparison of source MCP servers](/blog/mcp-servers-for-finding-sources#open-web) lists options that work without one.

Using Hermes, Claude Code or Codex instead? The [Hermes guide](/blog/hermes-agent-writing-sources) covers `hermes mcp test` and cron jobs, the [Claude Code guide](/blog/claude-code-blog-sources) covers the plugin's OAuth sign-in, and the [Codex guide](/blog/codex-writing-sources) covers its API-key setup and `codex exec`.

<h2 id="questions">Questions</h2>

### How do I add an MCP server to OpenClaw?

Add it under `mcp.servers` in the Gateway config, through **Settings → MCP** in the Control UI, or with `openclaw mcp add`. A remote server needs a `url` and a `transport` such as `streamable-http`. Then run `openclaw mcp doctor <name> --probe`, because saving a definition does not prove the server answers.

### How do I pass an API key to an MCP server in OpenClaw without putting it in the config?

Put the key in an environment variable the Gateway can read, such as `CITEGUILD_API_KEY` in `~/.openclaw/.env`, and reference it in the header value as `Bearer ${CITEGUILD_API_KEY}`. OpenClaw substitutes the variable when it loads the config. In our test on OpenClaw 2026.12.8, `openclaw mcp add` rejected that header with a `401` during its pre-save check, while the same definition written to the config passed `openclaw mcp doctor --probe`.

### Should OpenClaw use CiteGuild's MCP server or the CLI?

Either works. The MCP server is the shorter route on a Gateway that already manages MCP servers: the Gateway owns the connection and the tools go through OpenClaw's tool policy. The `citeguild` CLI suits agents that work through a shell, but it needs the exec tool, a Go toolchain to install, and the key in the shell environment of every run.

### Can a scheduled OpenClaw job search CiteGuild?

Yes, with the API-key setup. The key is read from the Gateway's environment, so no one has to sign in before the job runs. With OAuth, OpenClaw withholds the server's tools until someone has signed in, so a job could start without them. Run the search once by hand before you schedule it.

### Does citing a CiteGuild result earn a backlink or require one?

No. A result is a candidate for the writer to judge. CiteGuild does not require, buy or guarantee links, and citing a member article creates no obligation in either direction.

## Sources

- OpenClaw, [Connect MCP servers](https://docs.openclaw.ai/tools/mcp), checked December 20, 2026.
- OpenClaw, [MCP transports and OAuth](https://docs.openclaw.ai/cli/mcp/transports), checked December 20, 2026.
- OpenClaw, [Configuration: environment, secrets and includes](https://docs.openclaw.ai/gateway/config-secrets-env), checked December 20, 2026.
- OpenClaw, [Agent workspace](https://docs.openclaw.ai/concepts/agent-workspace), checked December 20, 2026.
- CiteGuild, [hosted MCP and authentication contract](https://github.com/LVTD-LLC/citeguild/blob/f485233ba32c28fda10837e4ed6a1ae624ae4ae4/apps/pages/content/docs/features/mcp.md), at the revision deployed December 19, 2026.
