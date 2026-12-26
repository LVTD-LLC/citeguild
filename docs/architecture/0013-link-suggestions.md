# ADR 0013: Suggest links from stored article vectors

- Status: Accepted
- Date: 2026-12-24

## Decision

`LinkSuggestion` stores one candidate link from an owner's article to another
active article: on the same site (`internal`) or on another member's site
(`network`). `apps/core/link_suggestions.py` owns generation, listing and
decisions; the dashboard, `/api/v1/link-suggestions` and the MCP tools call it.

Generation reuses the whole-article vector already stored for each article. A
scan queries Qdrant with that vector, once scoped to the article's own project
and once to every other eligible project, then keeps at most three candidates
per layer that:

- score at least `LINK_SUGGESTION_MIN_RELEVANCE` and below 0.97 (near copies),
- do not share five or more sentences that make up at least 40% of the shorter
  page (edited copies, which score below 0.97),
- are not a legal, contact or sign-in page, judged by the whole URL path against
  common English, German, French and Spanish names; such a page is never a source
  either,
- share the article's primary language,
- are not already linked from the article, by resolved target or any known URL,
- have a sentence in the source article that shares at least two topic terms
  with the target and is not printed on both pages. That sentence is stored as
  the source passage.

No embedding or model provider is called. The passage match is lexical, so a
suggestion says two pages share a subject, not that one supports a claim in the
other. Claim-level verification would need a model call per pair and is
deferred until acceptance data shows it is needed.

## Lifecycle

`scan_due_articles` runs every 30 minutes, takes a cache lock, and scans up to
200 articles that have no `LinkSuggestionScan`, whose content hash changed, or
whose last scan is over seven days old. A failed index call ends the run and
leaves the remaining articles due.

A rescan updates or deletes open rows only. Approved and dismissed rows are the
owner's decision and are never reopened or regenerated, because the pair is
unique. When the crawler has observed the link, an open or approved row becomes
`linked`, which is terminal.

When the matching rules change, a migration clears `LinkSuggestionScan` so every
article is compared again in batches. An old worker that scans during the deploy
leaves its batch on the old rules until the weekly rescan. Suggestions and decisions are not touched
until an article's rescan, which then follows the rules above.

## Access

Rows are owned through `project`. Listing filters by the authenticated owner and
hides rows whose source or target is no longer active or eligible. Network
suggestions expose only the fields search already returns for another member's
article, plus one stored passage. The target's owner is never shown or notified,
and nothing is counted between members.

CiteGuild does not edit member sites and does not store or propose anchor text.
