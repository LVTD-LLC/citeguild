---
title: "How to Add Source Search to a Hermes Agent Writing Workflow"
description: "Connect CiteGuild's MCP server to Hermes Agent with the API key in .env, limit it to two tools, test it, and give scheduled writing jobs a source rule."
published_at: "2026-12-21"
updated_at: "2026-12-21"
author: "CiteGuild"
keywords: ["hermes agent mcp", "hermes agent mcp setup", "hermes agent mcp server", "hermes agent mcp config", "hermes agent writing sources"]
topics: ["AI writing agents", "Hermes Agent", "MCP", "source selection"]
related: [openclaw-writing-sources, n8n-blog-writing-sources, stop-ai-inventing-citations]
howto_steps:
  - name: "Put the API key in the profile's .env"
    text: "Add CITEGUILD_API_KEY to ~/.hermes/.env, or the .env of the profile that writes, and restrict the file to your user. Never put the key in config.yaml."
  - name: "Add the CiteGuild server to mcp_servers"
    text: "Define a citeguild server in config.yaml with url https://citeguild.com/mcp/, an Authorization header of Bearer ${CITEGUILD_API_KEY}, tools.include listing search_member_articles and get_user_info, and resources and prompts set to false."
  - name: "Test the connection"
    text: "Run hermes mcp test citeguild and confirm it reports Connected and discovers two tools, then start a new session or run /reload mcp."
  - name: "Add a source rule to the project's context file"
    text: "Tell the agent to search member articles with the claim sentence, treat every result as an unverified candidate, and narrow or remove claims nothing supports. Put it in the context file Hermes loads for that project."
  - name: "Give scheduled jobs the rule and the tools"
    text: "Create writing jobs with --workdir pointing at the project so its context file loads, make sure the job's toolsets include mcp-citeguild, and run the prompt once by hand first."
faqs:
  - question: "How do I add an MCP server to Hermes Agent?"
    answer: "Run hermes mcp add with a name and --url for a remote server, or add an entry under mcp_servers in ~/.hermes/config.yaml with a url and optional headers. Then run hermes mcp test with the server name, and start a new session or run /reload mcp so a running session loads it."
  - question: "How do I pass an API key to an MCP server in Hermes without putting it in config.yaml?"
    answer: "Put the key in the profile's .env file and reference it in the header as Bearer ${CITEGUILD_API_KEY}. Hermes resolves the reference when it connects. If the variable is missing, Hermes 1.0.8 refuses to connect and names the variable instead of sending the placeholder. hermes mcp add --auth header does this for you, under the name MCP_CITEGUILD_API_KEY."
  - question: "Should Hermes use CiteGuild's MCP server or the CLI?"
    answer: "Either works. MCP is the shorter setup: Hermes holds the connection, filters the tools, and can check the server before a scheduled job spends tokens. The citeguild CLI suits a workflow that already runs through the terminal tool. In Hermes 1.0.8, do not reference the CLI's CITEGUILD_API_KEY in an MCP header as well, because Hermes then strips that variable from terminal commands."
  - question: "Can a scheduled Hermes cron job search CiteGuild?"
    answer: "Yes, with the API-key setup. Cron jobs start detached from any project, so pass --workdir for the project whose context file holds the source rule, and make sure the job's toolsets include mcp-citeguild. If the server never connected or its key was rejected, Hermes 1.0.8 blocks a job that names it in enabled_toolsets before any model call."
  - question: "Does citing a CiteGuild result earn a backlink or require one?"
    answer: "No. A result is a candidate for the writer to judge. CiteGuild does not require, buy or guarantee links, and citing a member article creates no obligation in either direction."
---

*Tested on December 21, 2026, against Hermes Agent v1.0.8 and CiteGuild's hosted MCP server, using Hermes's MCP, configuration, context-file, cron and security documentation as published that day.*

A Hermes agent that drafts articles on a schedule gets its sources from whatever search tool it has. Web search is the right tool for release notes, documentation and statistics. It is a weak way to find the practitioner write-up behind a sentence like "moving the job queue into Postgres removed a class of lost retries", and that is the kind of sentence an unattended job tends to leave uncited, or cite to a page that only matches the topic.

This guide connects Hermes to CiteGuild's member-article search as a separate source step. You will put the API key in the profile's `.env` instead of `config.yaml`, add the server with a tool filter, test it with Hermes's own probe, and write a context-file rule so the agent treats every result as a candidate rather than a citation. The last section covers the part that trips up scheduled jobs: by default they load no project context and only the tools you gave the `cron` platform.

On this page: [what this adds](#what-this-adds), [before you start](#before-you-start), [store the key](#store-the-key), [add the server](#add-the-server), [test the connection](#check-the-connection), [a source rule](#source-rule), [scheduled jobs](#scheduled-jobs), [the CLI alternative](#cli-alternative), [when to skip this step](#when-to-skip), and [questions](#questions).

<h2 id="what-this-adds">What this adds to a Hermes writing workflow</h2>

Hermes Agent connects to Model Context Protocol servers listed under `mcp_servers` in `~/.hermes/config.yaml`. Each server's tools are registered with an `mcp__<server>__` prefix, and each server also becomes a toolset named `mcp-<server>`, which is how you give its tools to one platform or one cron job and not another.

CiteGuild runs a hosted MCP server at `https://citeguild.com/mcp/`. A writing agent needs two of its tools. `search_member_articles` searches whole articles that members have submitted through their XML sitemaps. `get_user_info` confirms which account the connection uses. Both are marked read-only. CiteGuild is not web search: it returns candidates from its member network only, it does not decide what to cite, and an empty result means the network does not cover the claim yet. Keep your web search and fact-check steps. This adds a different kind of evidence next to them.

<h2 id="before-you-start">Before you start</h2>

You need:

- **A Hermes install you can configure.** The commands below use `hermes mcp`. If you run named profiles, each one has its own config and `.env`; set up the profile that does the writing.
- **A CiteGuild member account.** Membership is free. CiteGuild is in early access: [join the waitlist](/waitlist) and you get a signup link by email. [The membership page](/pricing) explains how to join. You do not need to submit a site of your own before you search.
- **A CiteGuild API key.** Open **Settings** in your [dashboard](/home) to generate one. A new or rotated key is shown once, and rotating revokes the previous key immediately.

<h2 id="store-the-key">Put the API key in the profile's .env</h2>

CiteGuild accepts an API key as `Authorization: Bearer <key>` or `X-API-Key: <key>` on the MCP endpoint. It does not accept keys in query strings, so never put the key in the server URL.

Hermes resolves `${VAR}` references anywhere in a server entry, URL and headers included. Values come from the active profile's secret scope and fall back to the process environment, and Hermes's documentation says to put the secret in `~/.hermes/.env`. Add one line:

```text
CITEGUILD_API_KEY=<your key from CiteGuild settings>
```

Then `chmod 600 ~/.hermes/.env` so only your user can read it. For a named profile, use that profile's `.env` instead of the default one.

Do not paste the key into a chat and ask the agent to "set it up". Hermes's own connection tool refuses to collect API keys through chat for that reason: the value would sit in the conversation.

<h2 id="add-the-server">Add the CiteGuild server</h2>

Add this entry to `~/.hermes/config.yaml`. If the file already has an `mcp_servers` block, add `citeguild` inside it rather than starting a second block:

```yaml
mcp_servers:
  citeguild:
    url: "https://citeguild.com/mcp/"
    headers:
      Authorization: "Bearer ${CITEGUILD_API_KEY}"
    tools:
      include: [search_member_articles, get_user_info]
      resources: false
      prompts: false
```

This is the exact definition we tested. Three details matter:

1. **Keep the trailing slash** in `https://citeguild.com/mcp/`. It is the complete server address. A `url` entry uses Streamable HTTP unless you set `transport: sse`, so no transport field is needed.
2. **`tools.include` lists the two tools a writing agent needs.** Listing them explicitly means the server's other tools, and any CiteGuild adds later, do not reach your agent until you decide to include them.
3. **`resources: false` and `prompts: false` keep it to two tools.** CiteGuild's server also advertises MCP prompts and resources. Hermes registers four extra utility tools (`list_resources`, `read_resource`, `list_prompts`, `get_prompt`) for any server that does, unless you turn them off. A writing agent only needs the search.

You can also add the server interactively:

```bash
hermes mcp add citeguild --url https://citeguild.com/mcp/ --auth header
```

Hermes asks whether the server needs authentication, prompts for the token without echoing it, and stores it in `.env` as `MCP_CITEGUILD_API_KEY`, with only `Bearer ${MCP_CITEGUILD_API_KEY}` written to `config.yaml`. It then connects, lists the tools and asks whether to enable all of them. In our test this saved a working entry. Choosing "enable all" did not write an `include` list or turn off the utility tools, so add the `tools` block above afterwards. If you go this route, the variable is `MCP_CITEGUILD_API_KEY`, not `CITEGUILD_API_KEY`; that matters again in the [CLI section](#cli-alternative).

Keep one CiteGuild definition per profile. Two entries for the same account give you two places to update a key and two sets of tools for the agent to choose between.

<h2 id="check-the-connection">Test the connection</h2>

A saved entry proves nothing about reachability. Run:

```bash
hermes mcp test citeguild
```

On our test install it printed:

```text
  Testing 'citeguild'...
  Transport: HTTP → https://citeguild.com/mcp/
    Authorization: ***
  ✓ Connected (2882ms)
  ✓ Tools discovered: 2

    get_user_info                        Return safe account and profile details for the authent...
    search_member_articles               Find relevant active member articles for a query or dra...
```

Then start a new session, or run `/reload mcp` in an open one, so the agent sees the tools. Inside a session they are `mcp__citeguild__search_member_articles` and `mcp__citeguild__get_user_info`. Ask the agent: `Call the CiteGuild get_user_info tool and tell me which account it returns.` Don't read the `has_active_subscription` field as account status: membership is free, so it is normally `false`.

The two failures we reproduced read like this:

- **Variable not set:** `${CITEGUILD_API_KEY} in url/headers is not set in this profile's .env or secret source`. Hermes refuses to connect rather than send the literal placeholder. Check which profile you are running and that its `.env` has the line.
- **Wrong or revoked key:** `credentials rejected (HTTP 401 ...)`. After a rejected header, Hermes parks the server and stops retrying the same value. Put the new key in `.env`, then run `/reload mcp` or wait for the next self-probe.

If a search fails with `account_inactive`, the problem is account access, not the query. A reworded search will not fix it.

<h2 id="source-rule">A source rule in the project's context file</h2>

Connecting a tool does not tell the agent when to use it. Hermes loads a project context file from the working directory at the start of a session. Only one kind is loaded, first match wins: `.hermes.md` or `HERMES.md`, then `AGENTS.override.md`, then `AGENTS.md`, then `CLAUDE.md`, then `.cursorrules`. Put the rule in whichever of those your writing project already has. A rule added to `AGENTS.md` in a project that also has a `.hermes.md` is never read. `SOUL.md` is the wrong place: it sets the agent's identity and tone for the whole install, not per-project rules.

```text
## Sources for articles
- Draft claims as sentences before searching for sources.
- For claims about practitioner experience or implementation tradeoffs,
  call mcp__citeguild__search_member_articles with the claim sentence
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

The rule puts the search after the draft has claims in it. A topic-level search at the start of a piece returns articles about the topic in general, and that is how unrelated citations end up attached to sentences that did not need them.

| Claim in the draft | Evidence it needs | Tool for a Hermes agent |
| --- | --- | --- |
| "Version 5.2 changed the default isolation level" | The project's release notes or versioned docs | Web search, then the primary page |
| "A 2025 survey found most teams retry failed jobs" | The original study or dataset | A scholarly index or the publisher's own page |
| "Moving the queue into Postgres removed a class of lost retries" | A practitioner's write-up of doing it | `mcp__citeguild__search_member_articles` with the claim sentence |
| "Our product supports this" | Your own documentation | Your repository, not an external source |

Only the third row is CiteGuild's job. Each result has a title, canonical URL, domain, excerpt, relevance score, language and a last-seen timestamp, and none of those fields says the article supports your sentence. The relevance score ranks candidates against the query; it is not a measure of accuracy. Our source guide has a [field-by-field evidence record](/blog/find-sources-ai-writing#hand-off-evidence) for what to keep once the agent has read a candidate, and our [citation check](/blog/stop-ai-inventing-citations) fails any link the agent never actually retrieved.

<h2 id="scheduled-jobs">Running the search from a cron job</h2>

Scheduled writing is where most of the setup above pays off, and where two Hermes defaults catch people out.

**Cron jobs load no project context by default.** Hermes's cron documentation says jobs run detached from any repository: no `AGENTS.md`, `CLAUDE.md` or `.cursorrules`. Point the job at the project so the source rule loads:

```bash
hermes cron create "0 6 * * 1-5" \
  "Draft the next article in briefs/ and follow the project's source rules." \
  --workdir /home/me/writing-project
```

The path must be an absolute directory that exists. A job without `--workdir` can still follow the rule, but only if it travels in the prompt or an attached skill, because a cron run starts a fresh session with nothing else.

**Cron jobs get the `cron` platform's toolset.** Unless a job sets its own `enabled_toolsets`, it gets the tools configured for the `cron` platform in `hermes tools`, not the ones your interactive sessions have. Make sure that set includes `mcp-citeguild`, or create the job from chat with `mcp-citeguild` in its `enabled_toolsets`. The second option has a useful side effect. Before a run starts, Hermes 1.0.8 checks every MCP server named in the job's `enabled_toolsets`. If one never connected, or is parked on rejected credentials, the job is marked `blocked_config`, one alert is sent, and no model call is made. A revoked CiteGuild key then stops the job instead of producing a draft written without its source step.

Use the API-key setup for cron. Hermes also supports OAuth for MCP servers, including a device-code flow for headless machines, and CiteGuild's server supports OAuth discovery and dynamic client registration. But background reconnects never open a browser, so when an OAuth grant can no longer be refreshed, the server parks until someone signs in again. We tested the API-key route on Hermes, not OAuth.

Two more details from Hermes's MCP reference matter for unattended runs:

- **Read-only tools are retried after a dropped session.** If a remote server's transport session expires mid-call, Hermes transparently replays the call only for tools annotated `readOnlyHint: true`. Both of these tools carry that annotation, so leave the server's `trust` at its default.
- **Run the prompt once by hand first,** with the same profile and toolsets the job will use. The source rule tells the agent to report a failed search and continue without the source. A job that silently drops the step and keeps the claim is how invented citations reach a published post.

After you rotate the key in CiteGuild, update `.env` and run `/reload mcp` or restart the gateway. The old value stops working immediately.

<h2 id="cli-alternative">The CLI alternative</h2>

CiteGuild also ships a `citeguild` command for agents that work through a shell, and it is a reasonable fit for Hermes's terminal tool. It uses the same v1 search contract and prints stable JSON with `citeguild search --json`. The trade-offs compared with MCP:

| | MCP server | `citeguild` CLI |
| --- | --- | --- |
| Who holds the connection | Hermes, per profile | Each terminal command |
| Where the key lives | The profile's `.env`, referenced in a header | The terminal's environment as `CITEGUILD_API_KEY` |
| Install | A `config.yaml` entry | A Go 1.25+ toolchain and `go install` |
| Checked before a cron run | Yes, when the job names `mcp-citeguild` | No |

One interaction is specific to Hermes. Its terminal strips credentials from the commands the agent runs, and in 1.0.8 that includes any variable `config.yaml` references in a credential field, MCP `headers` included. We called the environment filter Hermes 1.0.8 applies to local terminal commands with three configurations:

- With no CiteGuild MCP entry, `CITEGUILD_API_KEY` reached the command.
- With the MCP entry above, which references `${CITEGUILD_API_KEY}`, it was removed, and listing it under `terminal.env_passthrough` did not bring it back.
- With the entry `hermes mcp add` writes, which references `${MCP_CITEGUILD_API_KEY}`, `CITEGUILD_API_KEY` reached the command again.

So pick one route per profile. If you want the CLI as well as MCP, keep the MCP header on `MCP_CITEGUILD_API_KEY` and remember that a key rotation then means updating two lines. If you use the CLI, also set `CITEGUILD_API_BASE=https://citeguild.com/api`: the pinned build in the [CLI instructions](https://github.com/LVTD-LLC/citeguild/blob/7ae1011af6b60a9ddc51254f280efc6695d80e30/cli/README.md) still defaults to CiteGuild's former host.

<h2 id="when-to-skip">When to skip this step</h2>

CiteGuild is the wrong tool for some pieces, and adding it anyway slows the agent down without improving the sources:

1. **The piece rests on statistics or research.** Survey numbers, benchmarks and study findings should come from the original publisher or a scholarly index. A member article that repeats a number is not its source.
2. **The topic is breaking or very recent.** CiteGuild only knows articles that participating publishers have submitted and it has indexed. For this week's release or announcement, use web search and cite the original.
3. **You do not have an account yet.** Searching requires an active member account. [Join the waitlist](/waitlist) to get one. Until then, keep your existing research step. Our [comparison of source MCP servers](/blog/mcp-servers-for-finding-sources#open-web) lists options that work without one.

Using another agent? The [OpenClaw guide](/blog/openclaw-writing-sources) keeps the key in the Gateway's environment, the [Claude Code guide](/blog/claude-code-blog-sources) covers the plugin's OAuth sign-in, and the [Codex guide](/blog/codex-writing-sources) covers its API-key setup and `codex exec`.

<h2 id="questions">Questions</h2>

### How do I add an MCP server to Hermes Agent?

Run `hermes mcp add <name> --url <endpoint>` for a remote server, or add an entry under `mcp_servers` in `~/.hermes/config.yaml` with a `url` and optional `headers`. Then run `hermes mcp test <name>`, and start a new session or run `/reload mcp` so a running session loads it.

### How do I pass an API key to an MCP server in Hermes without putting it in config.yaml?

Put the key in the profile's `.env` file and reference it in the header as `Bearer ${CITEGUILD_API_KEY}`. Hermes resolves the reference when it connects. If the variable is missing, Hermes 1.0.8 refuses to connect and names the variable instead of sending the placeholder. `hermes mcp add --auth header` does this for you, under the name `MCP_CITEGUILD_API_KEY`.

### Should Hermes use CiteGuild's MCP server or the CLI?

Either works. MCP is the shorter setup: Hermes holds the connection, filters the tools, and can check the server before a scheduled job spends tokens. The `citeguild` CLI suits a workflow that already runs through the terminal tool. In Hermes 1.0.8, do not reference the CLI's `CITEGUILD_API_KEY` in an MCP header as well, because Hermes then strips that variable from terminal commands.

### Can a scheduled Hermes cron job search CiteGuild?

Yes, with the API-key setup. Cron jobs start detached from any project, so pass `--workdir` for the project whose context file holds the source rule, and make sure the job's toolsets include `mcp-citeguild`. If the server never connected or its key was rejected, Hermes 1.0.8 blocks a job that names it in `enabled_toolsets` before any model call.

### Does citing a CiteGuild result earn a backlink or require one?

No. A result is a candidate for the writer to judge. CiteGuild does not require, buy or guarantee links, and citing a member article creates no obligation in either direction.

## Sources

- Hermes Agent, [MCP (Model Context Protocol)](https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp), checked December 21, 2026.
- Hermes Agent, [MCP config reference](https://hermes-agent.nousresearch.com/docs/reference/mcp-config-reference), checked December 21, 2026.
- Hermes Agent, [Context files](https://hermes-agent.nousresearch.com/docs/user-guide/features/context-files), checked December 21, 2026.
- Hermes Agent, [Scheduled tasks (cron)](https://hermes-agent.nousresearch.com/docs/user-guide/features/cron), checked December 21, 2026.
- Hermes Agent, [Security: environment variable passthrough](https://hermes-agent.nousresearch.com/docs/user-guide/security#environment-variable-passthrough), checked December 21, 2026.
- Hermes Agent source, [terminal environment policy at v1.0.8](https://github.com/NousResearch/hermes-agent/blob/a6a705983d77be85fa50121eb5f7768f4f6c321d/terminal_backends/local_env_policy.py).
- CiteGuild, [hosted MCP and authentication contract](https://github.com/LVTD-LLC/citeguild/blob/7ae1011af6b60a9ddc51254f280efc6695d80e30/apps/pages/content/docs/features/mcp.md), at the revision deployed December 20, 2026.
