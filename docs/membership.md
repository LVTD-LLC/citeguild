# Free membership and the waitlist

Membership is free and needs no invitation or payment. Public pages lead to the
waitlist at `/waitlist`: a visitor leaves an email and, optionally, a name, a
site, and a note. Each new request queues an admin notification so the owner can
reply personally with the signup link. Requests are stored once per email as
`WaitlistEntry` rows, rate-limited per network, and listed in the Django admin;
`invited_at` records when the owner sent a link and is set by hand.

The signup pages (`/accounts/signup/` and passkey signup) are not linked from
public pages but accept anyone who opens them. Email verification remains
mandatory. Operators can pause all new registrations, including social
signup, with `ALLOW_SIGNUPS=False`; this does not block existing logins, and the
paused page points to the waitlist.

Active accounts may submit/manage sites and search via API, CLI, and MCP without
Stripe status checks. Disabled users and suspended projects remain excluded from
indexing and retrieval. Billing status fields in existing APIs remain billing
facts, not membership/access flags. Stripe webhooks and the billing portal remain
for legacy subscriptions; new checkout attempts redirect to the dashboard without
calling Stripe. This deployment does not itself cancel subscriptions or issue
refunds. Such billing changes require a separate operator action.

## First source search

The membership page and password/passkey signup pages link to the public
[first-search walkthrough](https://citeguild.com/blog/find-sources-ai-writing#search-with-mcp).
Reading it does not require an account. Running a search requires membership;
after joining and verifying their email, members can connect an agent from the
dashboard without first submitting a site. Publisher sitemap submission is a
separate path and does not guarantee a citation.
