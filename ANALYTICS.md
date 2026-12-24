# CiteGuild Product Analytics Contract

CiteGuild uses PostHog for consented product analytics. This file is the
canonical measurement contract for humans and coding agents. Instrument only
events supported by implemented behavior; when a domain feature lands, add its
canonical event in the same PR.

## Measurement Goal

The decisive question is whether members supply legitimate articles and
writing agents repeatedly retrieve useful sources, producing a growing graph
of detected citations at sustainable crawl and embedding cost.

Primary funnel:

1. Account signs up.
2. No invitation or payment is required before account creation.
3. First sitemap-backed site is added.
4. First sitemap sync completes and at least one article becomes searchable.
5. Copy Prompt is copied or an MCP or API integration first searches.
6. Search becomes recurring for the account/agent.
7. A member-to-member citation is detected and retained.

Track conversion and elapsed time between these milestones. Do not substitute
pageviews or raw search volume for successful indexing, repeat retrieval, and
detected network activity.

## Canonical Metrics

- Active active accounts and subscription retention.
- Sites added per active active account.
- Sitemap sync success rate and time to first searchable article.
- Active/inactive article counts and content-change/index refresh rate.
- Search queries and querying days per account, agent, and interface.
- Searches with results, result selection/use when explicitly reported, and
  repeat search retention.
- Active detected citations, distinct giving/receiving sites, new citations,
  and citation retention.
- Crawl, extraction, embedding, Qdrant, and storage cost per account/site/page.

## Identity and Source of Truth

- Authenticated browser and server events use the profile ID as `distinct_id`;
  never use email. Add bounded `account_id`, `site_id`, `article_id`, or
  `sync_id` only when needed and authorized.
- Stripe webhook-confirmed state is subscription truth. Backend persistence is
  site/article/sync/citation truth. A successful shared search service call is
  retrieval truth; transport clicks or request starts are intent signals only.
- MCP, API, dashboard, and background-worker events use the same event
  names. Distinguish surfaces with `interface` (`dashboard`, `mcp`,
  `api`, `worker`) rather than separate names.
- Server events include `event_version`, `environment`, `profile_id`, and
  `current_state` when those fields are applicable.
- Use deterministic idempotency keys for critical server conversions and job
  milestones so retries do not inflate metrics.

## Event Contract

Event names are lowercase snake case, start with `citeguild_`, and describe a
completed action or durable state transition. Keep properties bounded and
schema-controlled.

Generated lifecycle events already available:

- `citeguild_signup_completed`
- `citeguild_user_logged_in`
- `citeguild_checkout_started`
- `citeguild_account_deleted`
- `citeguild_marketing_cta_clicked`

Canonical events to add with their corresponding MVP features:

- `citeguild_subscription_activated`: `plan_key=monthly_10_usd`,
  `subscription_state`, `is_first_activation`.
- `citeguild_site_created`: `site_id`, `interface`.
- `citeguild_sitemap_sync_completed`: `site_id`, `sync_id`, `outcome`, bounded
  `failure_type`, and new/changed/reactivated/inactivated/failed counts.
- `citeguild_article_indexed`: `site_id`, `article_id`, `index_reason`
  (`new`, `content_changed`, `repair`, `reactivated`). Prefer a batch event with
  counts when per-article volume would be noisy or costly.
- `citeguild_copy_prompt_copied`: `site_id`, `integration` (`mcp`,
  `api`, `generic`).
- `citeguild_search_completed`: `interface`, `result_count`, bounded
  `latency_bucket`, `excluded_own_domain`, and `outcome`.
- `citeguild_search_result_selected`: `interface`, `article_id`,
  `result_position`, and `selection_signal`; emit only when the caller reports a
  real selection/use signal.
- `citeguild_citation_detected`: `source_site_id`, `target_site_id`, bounded
  cross-account flag, and whether this is first observed/reactivated.
- `citeguild_subscription_ended`: bounded `reason` and prior tenure bucket.
- `citeguild_link_suggestion_decided`: `site_id`, `kind` (`internal`,
  `network`), `decision` (`approve`, `dismiss`, `reopen`), `interface`
  (`dashboard`, `api`, `mcp`). Emitted when an owner changes a suggestion's
  status. Carries no URLs, titles or passages. Acceptance rate is approvals over
  approvals plus dismissals; a suggestion later found on the page is a
  `linked` row in the database, not an event.

Use `track_event()` only after the action succeeds or a durable transition is
committed. For events with an `outcome`, allow only `success` or `failure` and a
small enumerated `failure_type`; never attach exception text or response bodies.

## Privacy Contract

- Browser capture is opted out by default, DOM autocapture is disabled, and
  pageviews are emitted manually only for allowlisted routes in
  `apps/core/context_processors.py` when a previously granted analytics choice
  is present. The consent notice is no longer displayed; visitors without a
  saved opt-in remain opted out. Removing the notice does not grant consent.
- Never send passwords, form values, API keys, payment/customer identifiers,
  full URLs, query strings, sitemap URLs/bodies, article content, search query
  or draft text, embeddings, result excerpts, anchor text, raw domains from
  private sites, IP addresses, exception content, or arbitrary model/tool data.
- Browser events use normalized Django route templates. Referrers are reduced
  to origin/domain. Campaign fields are limited to `utm_source`, `utm_medium`,
  `utm_campaign`, `utm_content`, `utm_term`, and `campaign_id`; advertising
  click IDs are removed.
- Declining analytics removes stored attribution. Logout resets the PostHog
  browser identity.
- AI observability remains separately opt-in and content-free. MCP analytics
  record protocol/tool usage but replace argument values with names and coarse
  types, remove tool responses, and drop exception payloads.

## Attribution

The browser stores sanitized first-touch and latest-touch attribution for up to
180 days after consent. Person properties use `first_touch_*` and
`current_touch_*`. Untagged internal navigation does not erase the latest
campaign.

## Validation and Schema Evolution

- Send browser and server events to the same PostHog project. Exclude
  non-production and staff traffic from decision dashboards.
- Before launch, validate one consented UTM-to-signup-to-Stripe activation flow,
  one sitemap-to-search flow, and one detected-citation flow without exposing
  prohibited data.
- Maintain dashboards for funnel conversion, activation time, search retention,
  citation growth/retention, ingestion reliability, and unit economics.
- Event/property changes require an `event_version` bump when semantics change,
  a migration/overlap plan for dashboards, and an update to this file.
- Run a daily ingestion-health check for recent critical events, failed sends,
  unexpected schema drift, and zero-volume anomalies.

Set `POSTHOG_BROWSER_HOST` to a first-party reverse proxy in production when
possible. Keep `POSTHOG_HOST` on the regional ingestion endpoint for server
capture. MCP usage is enabled when `POSTHOG_API_KEY` is set, and the ASGI
lifespan drains pending MCP events during graceful shutdown.

## Public content and service-host coverage (2026-10-12)

### First-search discovery links (2026-11-10)

Homepage and pricing links to the existing public MCP and REST
walkthroughs reuse `citeguild_marketing_cta_clicked`. Fixed `cta_name` values
are `source_search_mcp` and `source_search_api` (`source_search_cli` was
retired with the CLI in December 2026);
`cta_location` is `landing_source_search`, `pricing_source_search`, or
`landing_hero` (MCP only). The existing `destination` is the public guide path
without its fragment or query string. Consent defaults and event version 1
are unchanged. No new tracker, person property, query text, or credential is
collected.

Waitlist calls to action on public pages also reuse this event with `cta_name`
`waitlist`; `cta_location` is `site_header`, `landing_hero`,
`landing_membership`, `saas_link_building_hero`,
`saas_link_building_footer`, `blog_post_footer`, or `blog_index_footer`.
Submitting the waitlist form sends `cta_name` `waitlist_request` with
`cta_location` `waitlist_form`. No new property is collected, and nothing typed into the form is sent to analytics.

These events measure consented walkthrough-navigation intent, not successful
searches, source use, citations, or organic attribution. Compare them separately
with host-scoped backend retrieval truth below; a shared profile does not prove
a browser-session or acquisition join. Missing browser consent means missing
observations, not lack of interest. Do not add a citation or search-success event
when someone only follows a guide link.

Existing opted-in `$pageview` events may include `public_content_id`, in the
form `blog:<published-repository-slug>`. Only a successfully loaded public blog
view supplies it. Unknown posts, private routes, docs, and non-blog pages do
not. HTMX navigation and history restore replace or clear the value. It is
an event property, never a stored first/latest-touch or person property. Route
and URL properties remain normalized; consent defaults are unchanged.

Existing backend product events include `site_host`, the hostname from the
service's configured `SITE_URL`, not the inbound request host, customer domain,
or browser acquisition host. Filter both `environment=prod` and
`site_host=citeguild.com` for new production-service observations. Do not use
this field to relabel historical `.dev` traffic or claim a browser origin.
These are additive properties: event_version remains 1 because success,
identity, and consent semantics have not changed. Missing fields on older
events mean unknown coverage, not zero activity; segment before/after rollout.

Retrieval truth is `citeguild_search_completed` with `status=succeeded` and
`result_count>0`; `transport` identifies the caller surface. A returned source
is not a source selection, published citation, or caused backlink. No new
selection event is emitted. Use the existing profile distinct_id only for
prospective consented cohort association; an agent request does not share a
browser session merely because the profile matches. Session-entry attribution
and cross-device joins remain unverified. Exclude staff/QA/non-production and
known bots from reports without calling the remaining traffic proven human.
