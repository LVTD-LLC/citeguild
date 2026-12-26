---
title: Link suggestions
---

# Link suggestions

Source search helps while you write something new. Link suggestions look at the articles you have already published and list links that are not there yet.

Open a site from **Sites** and choose the **Suggestions** tab. There are two lists:

- **This site** shows a related page on the same site that your article does not link to.
- **Network** shows a related article on another member's site that your article does not link to.

Each suggestion shows your article, the sentence in it that is about the other page's subject, the other page and a sentence from it.

## What to do with a suggestion

1. Open the other page and read it. A suggestion means the two pages are about the same subject. It does not mean the other page supports your sentence.
2. If the link would help your reader, add it on your own site and choose **Approve** so you can find it later under **Approved**.
3. If it would not help, choose **Dismiss**. That pair is not suggested again. You can move it back to open from **Dismissed**.

Approving does not publish anything. CiteGuild never edits your site and does not propose anchor text. After you add a link, a later sync finds it and moves the suggestion to **Linked**.

Only you see your suggestions. The owner of the other page is not told, and no member owes another a link.

## How suggestions are made

CiteGuild compares each indexed article with the rest of your site and with other members' active articles, using the same article index that powers search. It leaves out:

- pages your article already links to
- pages that are near copies of your article, including edited copies that share many of the same sentences
- legal, contact and sign-in pages, such as `/privacy` and `/terms`
- pages in a different language
- pairs where no sentence in your article is about the other page's subject; a sentence printed on both pages does not count

Each article gets at most three suggestions per list. Articles are compared again about once a week and after their text changes, so new member articles are picked up. A new site's first suggestions appear within a few hours of its first index.

## API

`GET {{ api_base_url }}/v1/link-suggestions` lists suggestions for the account that owns the API key. Optional query parameters: `domain` (one of your site hosts), `kind` (`internal`, `network` or `all`; default `all`), `status` (`open`, `approved`, `dismissed` or `linked`; default `open`), `limit` (1 to 100) and `offset`.

```json
{
  "count": 1,
  "limit": 20,
  "offset": 0,
  "results": [
    {
      "id": "3f0e6f0e-5d1c-4f43-9a3e-6f8f0a3c2b11",
      "kind": "network",
      "status": "open",
      "relevance": 0.71,
      "site": "your-site.example",
      "source_title": "Deploying Django cheaply",
      "source_url": "https://your-site.example/deploy",
      "source_passage": "Deploying Django on a small server keeps hosting costs low.",
      "target_title": "Django hosting costs breakdown",
      "target_url": "https://member.example/hosting-costs",
      "target_domain": "member.example",
      "target_passage": "We tracked our Django hosting costs for twelve months.",
      "created_at": "2026-12-24T03:00:00Z",
      "decided_at": null,
      "linked_at": null
    }
  ]
}
```

`POST {{ api_base_url }}/v1/link-suggestions/{id}/decision` with `{"decision": "approve"}`, `"dismiss"` or `"reopen"` records your decision and returns the suggestion. It returns `409` once the link has been detected on your page.

## MCP

Agents can call `list_link_suggestions` and `decide_link_suggestion` with the same fields. A writing agent with access to your site's source can list open suggestions, read each related page, propose the edit to you and record the decision. See [MCP access](/docs/features/mcp/).
