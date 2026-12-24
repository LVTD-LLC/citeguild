# CiteGuild Product Contract

This file is the durable product source of truth for humans and coding agents.
The fuller rationale and competitive research live in the [CiteGuild product
memo](https://outline.gregagi.com/doc/citeguild-ai-native-editorial-link-network-ss3kILTcjB).

## Product

CiteGuild is a searchable network of member-published articles that AI content
agents use to discover and cite relevant sources while writing blog posts, SEO
content, and documentation.

Position it as an **AI-native editorial source network** or **the source network
for AI content agents**. Do not lead with backlink exchange, automated
backlinks, guaranteed rankings, or placements. CiteGuild helps agents find
useful sources; it does not buy, require, or guarantee a link.

## Customers and Users

- Members are founders, publishers, content teams, agencies, and
  operators with one or more legitimate sites.
- The primary active user is often a writing agent: Codex or Claude Code via
  MCP, OpenClaw or Hermes via CLI, and other automations via API.
- A customer may submit sites without connecting an agent. Onboarding should
  still make agent connection the obvious next step after the first index.

## Membership Contract

- Membership is free; payment is not required for any product feature.
- New members join through a public waitlist (`/waitlist`). The owner reads
  each request and replies personally with the signup link.
- Public pages lead to the waitlist. The signup page is not linked publicly but
  stays reachable by direct link and needs no invitation or code.
- Operators may pause all new registrations; existing accounts keep access.
- Each active account may add unlimited legitimate sitemap-backed sites, subject
  to anti-abuse, crawl-rate, storage, and security controls.
- New Stripe checkouts are disabled. Legacy subscription/invoice management and
  idempotent webhooks remain available; billing status does not gate access.
- `ALLOW_SIGNUPS=False` remains an operator-wide registration pause.

## Core Loop

1. A person joins the waitlist, receives a signup link from the owner, signs
   up, and verifies their email.
2. They submit a sitemap URL; CiteGuild infers the initial site name from the
   normalized host and lets them rename it later. Sitemap support is mandatory
   for MVP.
3. CiteGuild parses the sitemap (and sitemap indexes), fetches each page,
   extracts the main article, canonicalizes it, and records basic metadata.
4. CiteGuild creates one embedding for the whole article and stores the vector
   plus retrieval metadata in self-hosted Qdrant. PostgreSQL retains canonical
   account, site, article, sync, content, and link-graph state.
5. The dashboard shows indexing status and offers a Copy Prompt action to
   connect an agent.
6. MCP, CLI, and API callers search active articles with a topic, question,
   passage, or draft section. Results include enough context for the caller to
   judge usefulness; the caller chooses whether to cite one.
7. Approximately daily reconciliation discovers new URLs, refreshes changed or
   stale pages, and marks disappeared or confirmed unavailable pages inactive
   with a 30-day recovery window for confirmed sitemap removals.
8. Roughly weekly, CiteGuild compares each indexed article with the owner's
   other pages and with other members' articles, and lists link suggestions for
   links that are not there yet (see Link Suggestions).
9. Crawling observes outbound links. Cross-site member-to-member relationships
   are stored as detected citations with source, target, anchor, first/last
   seen, and active state. External and same-site links do not count as network
   citations.

## Interface Contract

- **MCP:** preferred for Codex and Claude Code; semantic member-article search
  is the minimum useful tool.
- **CLI:** preferred for OpenClaw, Hermes, shell agents, and scripts; support
  readable and JSON output.
- **API:** authenticated semantic search plus account/site operations needed by
  the dashboard and other automations.
- **Dashboard:** site CRUD, sitemap/sync state, page counts,
  recent sync errors, Copy Prompt onboarding, detected links given/received,
  and link suggestions.

## Link Suggestions

Search only helps while someone is writing. Link suggestions cover articles that
are already published, in two layers shown separately:

- **This site:** a related page on the same site that the article does not link
  to.
- **Network:** a related article on another member's site that the article does
  not link to.

Each suggestion names the owner's article, the passage in it that is about the
other page's subject, the other page, and a passage from that page. The owner
approves, dismisses or reopens it; a dismissed suggestion is not made again.
Approval is a note for the owner. CiteGuild never edits, drafts into or
publishes to a member's site, and never proposes anchor text. When a later
crawl observes the link, the suggestion is marked linked.

Suggestions are shown only to the owner of the article that would carry the
link. The owner of the other page is not told, and nothing counts toward any
balance between members: there is no reciprocity, credit or obligation.

Matching uses the stored whole-article embeddings, so it adds no embedding or
model cost. It does not check that the other page supports a specific claim;
the owner or their agent reads the page and decides. The dashboard, API and MCP
expose the same suggestions and decisions.

All search surfaces should share one service-level contract. Search only active
pages, rank primarily by vector relevance, allow own-domain exclusion, return
source metadata, and never auto-insert a result.

## MVP Scope

In scope:

- Waitlist-led account creation and free membership.
- Unlimited sitemap-backed projects/sites per active account.
- Sitemap and sitemap-index parsing.
- Safe HTML fetch, main-content extraction, metadata, canonicalization, and
  content hashing.
- One whole-article embedding per active page in self-hosted Qdrant.
- Authenticated semantic search through MCP, CLI, and API.
- Daily sitemap reconciliation and inactive soft deletion.
- Outbound-link extraction and detected member-to-member citations.
- Minimal dashboard and Copy Prompt onboarding.
- Read-only link suggestions for already indexed articles, within a site and
  across member sites, with owner decisions.
- CapRover deployment of app, workers, PostgreSQL, Redis, and Qdrant.

Explicitly deferred:

- Crawling sites without a sitemap.
- Paragraph-, chunk-, or idea-level embeddings, reranking, and advanced quality
  filters.
- Automatic customer-site editing or publishing.
- Guaranteed placements, reciprocity, credits, exchange balancing, outreach,
  chat, requests, negotiations, or manual editorial queues. Link suggestions
  are a private per-owner list, not a queue anyone else works or sees.
- Claim-level verification of suggestions by a language model, suggested
  edits, suggestion emails, and CMS or pull-request integrations.
- Public trust profiles or a public network graph.
- Multiple plans, trials, annual billing, per-site pricing, or agency features.

## Success Criteria

Measure active accounts, sites per active account, sitemap indexing success, active
articles, searches per connected account/agent, selected/used results when that
signal exists, link suggestions approved, dismissed and later detected as
links, detected citations and participating sites, citation retention,
member retention, and crawl/embedding/storage cost per account and page.

The decisive validation question is whether writing agents repeatedly search
CiteGuild and create a growing graph of genuinely relevant citations—not only
whether customers pay to submit a sitemap.

## Product Guardrails

- Optimize for reader usefulness and factual fit, not forced link volume.
- Label observed links as detected citations; never attribute causation without
  an explicit future signal.
- After 30 days continuously retired for sitemap removal, purge the article,
  aliases, embeddings, linked crawl payloads and relationships only after a
  fresh sitemap confirms absence. Retain sync inventories and aggregate
  snapshots. Other inactivity reasons do not trigger this purge.
- Treat corpus quality, hostile content, weak retrieval, passive supply, and
  unlimited-account economics as first-order risks.
- Any proposal that changes pricing, scope, embedding granularity, data
  retention, attribution language, or interface priority must update this file
  and the product memo decision before implementation.
