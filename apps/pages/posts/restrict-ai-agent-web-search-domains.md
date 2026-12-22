---
title: "How to Restrict an AI Agent's Web Search to Trusted Domains"
description: "Domain filters for Claude, OpenAI, Perplexity, Tavily and Exa compared, plus one policy file and a script that checks a draft's links against it."
published_at: "2026-12-19"
updated_at: "2026-12-19"
author: "CiteGuild"
keywords: ["restrict AI agent web search to trusted domains", "openai web search allowed domains", "claude web search allowed_domains", "perplexity search domain filter", "tavily include domains"]
topics: ["AI writing agents", "source selection", "editorial workflows"]
related: [stop-ai-inventing-citations, mcp-servers-for-finding-sources, outbound-links-ai-writing]
howto_steps:
  - name: "Write one source policy"
    text: "Put the domains the agent may cite in an allow list and the domains it must never cite in a block list, in a single policy.json file."
  - name: "Generate the filter for your search API"
    text: "Run check_source_policy.py with --emit and the API name to print the domain filter in that API's format, and read every warning about rules the API cannot express."
  - name: "Restrict fetch and shell tools separately"
    text: "Apply the same domains to the agent's fetch tool and shell network access, because a search filter does not limit which URLs the agent can open."
  - name: "Check the finished draft"
    text: "Run check_source_policy.py on the final draft and the agent's sources file. It fails any link outside the allow list, inside the block list or on a non-ASCII hostname."
  - name: "Review each flagged link"
    text: "Replace the source, remove the claim or, after a person has reviewed the site, add its domain to the policy, then run the check again."
faqs:
  - question: "How do I limit an AI agent's web search to specific websites?"
    answer: "Pass a domain allow list on the search call: allowed_domains on Claude's web search tool, filters.allowed_domains on OpenAI's Responses API web_search tool, search_domain_filter on Perplexity's Search API, include_domains on Tavily and includeDomains on Exa. Then check the finished draft, because the filter only limits search results."
  - question: "Can I use an allow list and a block list together?"
    answer: "It depends on the API. Claude's web search tool returns a 400 error if a request has both allowed_domains and blocked_domains. Perplexity accepts both in one array, with a minus sign before excluded entries. OpenAI's documentation example sets both lists in one request, and Tavily and Exa have separate include and exclude parameters."
  - question: "Do domain filters include subdomains?"
    answer: "On Claude, OpenAI and Perplexity, a bare domain such as example.com also covers its subdomains, according to their documentation. Claude Code's WebFetch permission rules work the other way: domain:example.com matches only example.com, and subdomains need a separate *.example.com rule. Tavily's API reference does not say."
  - question: "Does a domain filter stop the agent from citing other sites?"
    answer: "No. It limits which results a search call returns. The agent can still cite a URL from memory, open a URL with a fetch or shell tool, or use results from another tool. Check the links in the finished draft against the same policy before publishing."
  - question: "Should a writing agent use an allow list or a block list?"
    answer: "Use an allow list when a closed set of authorities can answer the claims, such as official documentation, regulators or a few journals. Use a block list for broad topics where you only want to remove known bad sources. A strict allow list also blocks the small practitioner sites that are often the only first-hand source."
---

*Provider documentation on this page was checked on December 19, 2026, and the script was tested the same day. These APIs change; check the linked reference before you rely on a limit.*

The simplest way to stop a writing agent from citing content farms, scraped copies and your competitors' landing pages is to filter its search results by domain. Every major search API supports this. They disagree on almost everything else: one parameter or two, whether subdomains count, whether paths work, whether you can send an allow list and a block list together, and how many entries you get.

A filter on the search call also covers less than it seems. It does not stop the agent from citing a URL from memory, opening a page with a fetch tool or running `curl`. So a source policy needs two checkpoints: the filter, which narrows what the agent sees, and a check on the finished draft, which catches everything else.

This guide gives you both: a comparison of the domain filters in [Claude](#claude), [OpenAI](#openai), [Perplexity](#perplexity), [Tavily](#tavily) and [Exa](#exa), one [policy file](#write-the-policy) that generates all of them, and a [standard-library script](#policy-check) that checks a draft's links against the same file. It ends with [what filters miss](#what-filters-miss) and [questions](#questions).

<h2 id="filters-compared">Domain filters compared</h2>

| API | Allow | Block | Both in one request | Subdomains | Paths | Documented maximum |
| --- | --- | --- | --- | --- | --- | --- |
| Claude web search tool | `allowed_domains` | `blocked_domains` | No, returns 400 | Included; a named subdomain restricts to it | Yes, prefix match | Not stated |
| OpenAI Responses `web_search` | `filters.allowed_domains` | `filters.blocked_domains` | Shown together in the docs example | Included | Not documented | 100 per list |
| Perplexity Search API | `search_domain_filter` | Same array, entries prefixed `-` | Yes | Included | Yes, on path-segment boundaries | 200 entries in total |
| Tavily search | `include_domains` | `exclude_domains` | Separate parameters | Not stated | Not documented | 300 include, 150 exclude |
| Exa search | `includeDomains` | `excludeDomains` | Separate parameters | `*.example.com` form documented | Yes, prefix | 1,200 per list |

The rest of this section covers the rule in each API that is most likely to surprise you.

<h3 id="claude">Claude</h3>

On the Messages API, the [web search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool) takes `allowed_domains` or `blocked_domains`, not both: a request with both returns a 400 error. The [domain filtering rules](https://platform.claude.com/docs/en/agents-and-tools/tool-use/server-tools#domain-filtering) say entries have no scheme, a bare domain includes its subdomains, and a specific subdomain such as `docs.example.com` returns only that subdomain. Paths work for web search and match anything after the path.

Three details matter for a writing pipeline:

- **Web fetch ignores paths.** An entry with a path "never matches a web fetch URL," so `example.com/blog` can narrow search results but cannot be used to allow fetches of that section.
- **Wildcards go in the path only.** `example.com/*` is valid; `*.example.com` is rejected.
- **Organization settings win.** A request-level `allowed_domains` must be a subset of the allowed list an administrator set in the Claude Console, or the API returns a validation error.

Anthropic's documentation also warns that Unicode look-alike domains can bypass filters and recommends ASCII-only entries. The check script below fails any link whose hostname is not plain ASCII for the same reason.

Claude Code is different. Its [permission rules](https://code.claude.com/docs/en/permissions) control the WebFetch tool, and `WebFetch(domain:example.com)` matches `example.com` only. Subdomains need a separate `WebFetch(domain:*.example.com)` rule, which does not match the bare domain. The same page notes that a WebFetch rule alone does not prevent network access: if the agent can run Bash, it can still reach any URL with `curl` unless you also deny those commands and use the sandbox's network allowlist.

<h3 id="openai">OpenAI</h3>

In the [web search guide](https://developers.openai.com/api/docs/guides/tools-web-search), domain filtering uses a `filters` object with up to 100 `allowed_domains` or up to 100 `blocked_domains`. Entries omit the `https://` prefix, and subdomains are included. Filtering is only available on the Responses API's `web_search` tool.

The guide's own example sets both lists in one request. Its TypeScript version marks `blocked_domains` with `@ts-expect-error` because the published SDK omits that documented filter, so expect a type error there rather than a bug in your code.

The guide describes domains, not paths. The script below widens an allow entry like `nature.com/articles` to `nature.com` for OpenAI and drops path-level block entries rather than block the whole domain, and prints a warning for each. The draft check still enforces the path.

To audit what the search actually touched, request `include: ["web_search_call.action.sources"]`. OpenAI describes `sources` as the complete list of URLs the model consulted, which is usually longer than the list of inline citations.

<h3 id="perplexity">Perplexity</h3>

The [Search API domain filter](https://docs.perplexity.ai/docs/search/filters/domain-filter) uses one array, `search_domain_filter`, for both modes. A plain entry includes a site; an entry starting with `-` excludes it, and you can mix them: `["reddit.com", "-reddit.com/r/all"]` searches one site except one section. Up to 200 entries, each up to 253 characters, written without the protocol or `www`.

It is also the only API here that documents top-level domain entries: `".gov"` keeps results from every `.gov` domain. Paths match on segment boundaries, so `nature.com/articles` matches `/articles/abc` but not `/articlesextra`. The check script uses the same boundary rule.

<h3 id="tavily">Tavily</h3>

The [Tavily search reference](https://docs.tavily.com/documentation/api-reference/endpoint/search) allows up to 300 `include_domains` and 150 `exclude_domains`. The detail to read twice is `include_domains_mode`. The default, `restrict`, makes the list a hard filter. `prefer` "also searches the rest of the web, so results outside `include_domains` can still surface." If you set `prefer` to get better recall, your allow list has become a ranking hint, and only the draft check is still enforcing it.

The reference does not say how subdomains or paths are handled, so test with your own queries before relying on either.

<h3 id="exa">Exa</h3>

The [Exa search reference](https://exa.ai/docs/reference/search) takes up to 1,200 entries in `includeDomains` and in `excludeDomains`. Each entry can be a hostname, a hostname with a path prefix such as `example.com/docs`, or a wildcard subdomain such as `*.example.com`, which Claude rejects. Exa recommends these parameters over adding a `site:` operator to the query. Not every category supports every filter: the `people` category does not accept `excludeDomains` and returns a 400 error if you send it.

Because the reference lists `*.example.com` as a separate form, the script emits both `example.com` and `*.example.com` for each bare domain in your policy.

<h2 id="write-the-policy">1. Write one source policy</h2>

Keep the policy in one file the pipeline owns, not in each prompt:

```json
{
  "allow": ["docs.python.org", "peps.python.org", "nature.com/articles", "who.int"],
  "block": ["medium.com", "competitor.example"]
}
```

The script reads entries this way:

- **A hostname covers its subdomains.** `who.int` matches `www.who.int`. A leading `www.` in an entry is removed.
- **A path narrows the entry** on segment boundaries. `nature.com/articles` matches `/articles/abc`, not `/news`.
- **Block beats allow.** You can allow a site and block one section of it.
- **An empty allow list means "anything not blocked."** A non-empty one means "only these."
- **No schemes, wildcards or non-ASCII characters.** The script refuses entries that some API would read differently.

Choosing between the lists is an editorial decision, not a technical one. An allow list fits claims that only a closed set of authorities can settle: API behavior from official documentation, regulations from the regulator, trial results from the registry. A block list fits broad topics where good sources are spread thin and you only want to remove what you have already rejected.

A strict allow list has a cost writers notice later. The first-hand account of a migration, a pricing change or a failed launch is usually on one practitioner's blog, which no allow list written in advance will contain. Many teams keep two policies: a tight one for factual claims about products, standards and law, and a looser block-list policy for experience and opinion. The [source-selection guide](/blog/find-sources-ai-writing#choose-sources) covers which kind of source each claim needs.

<h2 id="policy-check">2. Save the policy script</h2>

Save this as `check_source_policy.py`. It needs Python 3 and nothing else. It does two jobs: `--emit` prints the policy as one API's domain filter, and the check mode reads Markdown or HTML drafts and JSON source lists and fails every link outside the policy.

```python
#!/usr/bin/env python3
"""Check a draft's links against one source policy, or print that policy as
the domain filter for a search API.

Usage:
  python3 check_source_policy.py policy.json draft.md [sources.json ...]
  python3 check_source_policy.py policy.json --emit API

API is claude, openai, perplexity, tavily, exa or citeguild.

policy.json holds {"allow": [...], "block": [...]}. Entries are a hostname
such as "nature.com" or a hostname and path such as "nature.com/articles".
A hostname also covers its subdomains. A block entry beats an allow entry.
Exit status 0 means every link is inside the policy. Anything else blocks.
"""

import json
import re
import sys
from urllib.parse import urlsplit

FENCES = ("`" * 3, "~" * 3)
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>]+)|<(https?://[^>\s]+)>|href=[\"']([^\"']+)")
LIMITS = {  # documented maximum entries per list, checked December 19, 2026
    "allowed_domains": 100,
    "blocked_domains": 100,
    "search_domain_filter": 200,
    "include_domains": 300,
    "exclude_domains": 150,
    "includeDomains": 1200,
    "excludeDomains": 1200,
    "excluded_domains": 20,
}


def parse_entry(raw):
    entry = raw.strip().lower().rstrip("/")
    if "://" in entry or "*" in entry or not entry.isascii() or not entry:
        sys.exit(
            f"Invalid policy entry {raw!r}: use a bare ASCII hostname, "
            "optionally with a path, and no scheme or wildcard."
        )
    host, _, path = entry.partition("/")
    if host.startswith("www."):
        host = host[4:]
    return host, "/" + path if path else ""


def load_policy(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    return (
        [parse_entry(e) for e in data.get("allow", [])],
        [parse_entry(e) for e in data.get("block", [])],
    )


def matches(url_host, url_path, entry):
    host, path = entry
    if url_host != host and not url_host.endswith("." + host):
        return False
    return not path or url_path == path or url_path.startswith(path + "/")


def label(entry):
    return entry[0] + entry[1]


def verdict(url, allow, block):
    parts = urlsplit(url)
    host = (parts.hostname or "").rstrip(".")
    if not host.isascii() or any(p.startswith("xn--") for p in host.split(".")):
        return "non-ASCII or punycode hostname; check it is not a look-alike domain"
    path = parts.path.rstrip("/").lower() or "/"
    for entry in block:
        if matches(host, path, entry):
            return f"blocked by '{label(entry)}'"
    if allow and not any(matches(host, path, entry) for entry in allow):
        return "outside the allowlist"
    return None


def links_in(path):
    if path.endswith(".json"):
        with open(path, encoding="utf-8") as handle:
            for row in json.load(handle):
                yield path, 0, row["url"]
        return
    in_fence = False
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if line.lstrip().startswith(FENCES):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            line = re.sub(r"`[^`]*`", "", line)
            for match in LINK.finditer(line):
                url = next(g for g in match.groups() if g)
                if url.startswith(("http://", "https://")):
                    yield path, number, url


def check(policy_path, files):
    allow, block = load_policy(policy_path)
    checked = failed = 0
    for path, number, url in (link for f in files for link in links_in(f)):
        checked += 1
        problem = verdict(url, allow, block)
        if problem:
            failed += 1
            where = f"{path} line {number}" if number else path
            print(f"FAIL {where}: {url}: {problem}")
    print(
        f"Checked {checked} links against {len(allow)} allow and "
        f"{len(block)} block entries. Outside policy: {failed}."
    )
    return 1 if failed else 0


def hosts_only(entries, keep_paths_as_host):
    out = []
    for host, path in entries:
        if path and not keep_paths_as_host:
            warn(f"'{host}{path}' dropped: this API filters by domain, not path.")
            continue
        if path:
            warn(f"'{host}{path}' widened to '{host}': this API filters by domain, not path.")
        if host not in out:
            out.append(host)
    return out


def warn(message):
    print("WARNING: " + message, file=sys.stderr)


def emit(policy_path, api):
    allow, block = load_policy(policy_path)
    if api == "claude":
        tool = {"type": "web_search_20250305", "name": "web_search"}
        if allow:
            tool["allowed_domains"] = [label(e) for e in allow]
            if block:
                warn(
                    "Claude accepts allowed_domains or blocked_domains, not both. "
                    "Only the allowlist is sent; the block entries are enforced "
                    "by this script's draft check."
                )
        elif block:
            tool["blocked_domains"] = [label(e) for e in block]
        config = tool
    elif api == "openai":
        filters = {}
        if allow:
            filters["allowed_domains"] = hosts_only(allow, keep_paths_as_host=True)
        if block:
            filters["blocked_domains"] = hosts_only(block, keep_paths_as_host=False)
        config = {"type": "web_search", "filters": filters}
    elif api == "perplexity":
        config = {
            "search_domain_filter": [label(e) for e in allow] + ["-" + label(e) for e in block]
        }
    elif api == "tavily":
        config = {}
        if allow:
            config["include_domains"] = hosts_only(allow, keep_paths_as_host=True)
        if block:
            config["exclude_domains"] = hosts_only(block, keep_paths_as_host=False)
    elif api == "exa":

        def expand(entries):
            out = []
            for host, path in entries:
                out.append(host + path)
                if not path:
                    out.append("*." + host)
            return out

        config = {}
        if allow:
            config["includeDomains"] = expand(allow)
        if block:
            config["excludeDomains"] = expand(block)
    elif api == "citeguild":
        if allow:
            warn(
                "CiteGuild search excludes domains but has no allowlist. "
                "The allowlist is enforced by this script's draft check."
            )
        hosts = hosts_only(block, keep_paths_as_host=False)
        config = {"excluded_domains": [h for host in hosts for h in (host, "www." + host)]}
    else:
        sys.exit("Unknown API. Use claude, openai, perplexity, tavily, exa or citeguild.")
    lists = config.get("filters", config) if api == "openai" else config
    too_long = [
        f"{key} has {len(value)} entries; the documented maximum is {LIMITS[key]}."
        for key, value in lists.items()
        if api != "claude" and isinstance(value, list) and len(value) > LIMITS[key]
    ]
    if too_long:
        print("ERROR: " + " ".join(too_long) + " Shorten the policy.", file=sys.stderr)
        return 1
    print(json.dumps(config, indent=2))
    return 0


def main(argv):
    if len(argv) == 4 and argv[2] == "--emit":
        return emit(argv[1], argv[3])
    if len(argv) >= 3 and not any(arg.startswith("-") for arg in argv[1:]):
        return check(argv[1], argv[2:])
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

<h2 id="emit-filters">3. Generate the filter for each API</h2>

Print the filter for the API your agent calls and paste it into the tool definition or request body:

```bash
python3 check_source_policy.py policy.json --emit claude
```

For the example policy, Claude gets the allow list and a warning, because it cannot take both lists:

```text
WARNING: Claude accepts allowed_domains or blocked_domains, not both. Only the allowlist is sent; the block entries are enforced by this script's draft check.
{
  "type": "web_search_20250305",
  "name": "web_search",
  "allowed_domains": [
    "docs.python.org",
    "peps.python.org",
    "nature.com/articles",
    "who.int"
  ]
}
```

If a list is longer than the API's documented maximum, the script prints an error and exits with status 1 instead of printing a filter the API would reject. Warnings go to standard error, so `--emit openai > filter.json` writes clean JSON while the warnings still show in the terminal. Read every warning: each one names a rule the API cannot express. With this policy, an allow list makes the block list redundant at search time, so dropping it from Claude loses nothing; with a policy that allows `example.com` and blocks `example.com/sponsored`, the block entry only takes effect in the draft check.

Then apply the same domains to the tools the filter does not cover. On Claude Code that means `WebFetch(domain:...)` permission rules plus a deny rule for `curl` and `wget`; on Claude's API, the web fetch tool takes its own `allowed_domains`, matched on the domain only. A fetch tool that can open any URL makes the search filter advisory.

<h2 id="check-draft">4. Check the finished draft</h2>

Run the check after the last edit, on the draft and on the list of pages the agent retrieved:

```bash
python3 check_source_policy.py policy.json draft.md sources.json
```

`sources.json` is the retrieval log from the [invented-citations guide](/blog/stop-ai-inventing-citations#record-sources): a JSON list of objects with a `url` field. Checking it as well tells you whether the agent read off-policy pages even when it did not cite them, which usually means a fetch or shell tool is unrestricted.

Output for a draft with three problems:

```text
FAIL draft.md line 12: https://www.nature.com/news/xyz: outside the allowlist
FAIL draft.md line 19: https://medium.com/@a/b: blocked by 'medium.com'
FAIL draft.md line 27: https://xn--pthon-8ya.org/docs: non-ASCII or punycode hostname; check it is not a look-alike domain
Checked 14 links against 4 allow and 2 block entries. Outside policy: 3.
```

The script skips images, relative links to your own site, inline code and fenced code blocks. It exits with status 1 when anything fails, so a pipeline can refuse to publish on that alone. Add the command to the same standing instructions as the [link policy](/blog/outbound-links-ai-writing#agent-policy) so the agent cannot report the article as ready before it passes.

<h2 id="reading-results">5. Fix each flagged link</h2>

| Result | What it usually means | Fix |
| --- | --- | --- |
| `outside the allowlist` | The agent cited a page it found through another tool or from memory, or the search filter is in `prefer` mode | Find the same fact on an allowed source, narrow the claim, or have a person review the site before adding it to the policy |
| `blocked by '...'` | A blocked site reached the draft through a route the search filter does not cover | Replace the source and restrict the tool that found it |
| `non-ASCII or punycode hostname` | An internationalized domain, or a look-alike of a real one | Open it and compare it with the real domain character by character; cite the real domain or remove it |

Do not let the agent edit the policy to make its own draft pass. Policy changes are an editor's decision, made once, for every future article.

<h2 id="what-filters-miss">What filters miss</h2>

A domain filter answers "which sites can search return?" It does not answer:

- **Is this page right?** An allowed domain can host an outdated page, a press release or a guest post. Judging the page is still the writer's job; the [source-selection guide](/blog/find-sources-ai-writing#check-support) covers when a page supports a claim.
- **Did the page say this?** A filtered, real URL can still be misquoted. The [citation check](/blog/stop-ai-inventing-citations#pre-publish-check) compares each cited passage and number with the live page.
- **Is a missing source a missing fact?** A tight allow list makes "I couldn't find a source" more common. That is the policy working; narrow the claim rather than widen the list mid-article.

<h2 id="where-citeguild-fits">Where CiteGuild fits</h2>

CiteGuild is a different kind of restriction. Its search covers only articles that members have submitted through their own sitemaps, so an agent searching it never sees the open web. It does not replace a web search API for news, statistics or official documentation.

As of December 19, 2026, CiteGuild search accepts up to 20 exact domains to exclude, through `excluded_domains` in MCP and the REST API or a repeated `--exclude-domain` flag in the CLI, typically your own site. It has no allow list. `--emit citeguild` prints your block list in that form and warns that the allow list is left to the draft check. Exclusions match the host in a member's sitemap URL exactly, so the script sends each domain with and without `www.`, which leaves room for 10 domains; a longer block list fails rather than printing a filter CiteGuild would reject.

CiteGuild results link to each member's own site, not to citeguild.com. A strict allow list will flag them, which is correct: a person should read the article and decide whether that publisher belongs in the policy. A result is a candidate, not an approved source. The [first-search guide](/blog/find-sources-ai-writing#search-with-mcp) shows how to run a search.

<h2 id="questions">Questions</h2>

### How do I limit an AI agent's web search to specific websites?

Pass a domain allow list on the search call: `allowed_domains` on Claude's web search tool, `filters.allowed_domains` on OpenAI's Responses API `web_search` tool, `search_domain_filter` on Perplexity's Search API, `include_domains` on Tavily and `includeDomains` on Exa. Then check the finished draft, because the filter only limits search results.

### Can I use an allow list and a block list together?

It depends on the API. Claude's web search tool returns a 400 error if a request has both `allowed_domains` and `blocked_domains`. Perplexity accepts both in one array, with a minus sign before excluded entries. OpenAI's documentation example sets both lists in one request, and Tavily and Exa have separate include and exclude parameters.

### Do domain filters include subdomains?

On Claude, OpenAI and Perplexity, a bare domain such as `example.com` also covers its subdomains, according to their documentation. Claude Code's WebFetch permission rules work the other way: `domain:example.com` matches only `example.com`, and subdomains need a separate `*.example.com` rule. Tavily's API reference does not say.

### Does a domain filter stop the agent from citing other sites?

No. It limits which results a search call returns. The agent can still cite a URL from memory, open a URL with a fetch or shell tool, or use results from another tool. Check the links in the finished draft against the same policy before publishing.

### Should a writing agent use an allow list or a block list?

Use an allow list when a closed set of authorities can answer the claims, such as official documentation, regulators or a few journals. Use a block list for broad topics where you only want to remove known bad sources. A strict allow list also blocks the small practitioner sites that are often the only first-hand source.
