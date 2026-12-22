# Blog Posts

Published blog posts live in `apps/pages/posts` as Markdown files. Every `*.md`
file in that directory is public on deploy at `/blog/{filename-slug}`.

Required frontmatter:

```yaml
---
title: Agent-managed workflows
description: A concise search snippet for the article.
published_at: 2026-07-04
---
```

Optional frontmatter:

```yaml
updated_at: 2026-07-04
author: Jane Doe
keywords:
  - Django
  - SaaS
topics:
  - product updates
canonical_url: https://example.com/blog/agent-managed-workflows
image: /static/blog/agent-managed-workflows.png
image_alt: Dashboard showing an agent-managed workflow
robots: index, follow
related:
  - another-published-slug
howto_steps:
  - name: Define the task
    text: Write the specific outcome before choosing an approach.
  - name: Verify the result
    text: Check the completed work against the outcome.
```

`related` lists up to three published slugs for the "Related guides" links at
the end of the article, in the order a reader should see them. Unknown,
`noindex`, and self-referencing slugs are ignored, and any open places are filled
with the newest posts that share the most `topics`.

Use `howto_steps` only for an actual instructional article. Each entry requires
nonblank `name` and `text` strings and must accurately summarize a visible step
in the article, in the same order. This adds optional `HowTo` structured data
alongside `BlogPosting` and breadcrumbs; omitted or empty steps add none.
Structured data does not guarantee a search feature or rich result.

Use lowercase filename slugs such as `agent-managed-workflows.md`. There is no
draft status or database sync path; keep unfinished posts outside this folder.

## Publisher research path

The SaaS source-readiness workflow at `/for/saas-link-building` links its
original-research step directly to the existing publisher methods worksheet at
`/blog/original-research-methods-template#methods-template`. Keep that anchor
usable and the worksheet's fictional-example and study-validation limits clear.
The same publisher page's `#missing-from-sitemap` section separates XML sitemap
inclusion, the site's Pages status, and query relevance. Keep this read-only
diagnosis distinct from the checklist for updating an already-indexed article.

## Member first-search path

The dashboard connection section links to protected MCP/API and CLI setup, then
to the public source guide at `/blog/find-sources-ai-writing#search-with-an-agent`.
Active members can search without first submitting a site. Copying the setup
prompt is not evidence of a completed connection or successful search.
