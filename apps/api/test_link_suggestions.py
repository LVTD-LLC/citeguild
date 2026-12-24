from uuid import uuid4

import pytest
from django.core.cache import cache

from apps.core.choices import LinkSuggestionKinds, LinkSuggestionStatuses
from apps.core.link_suggestions import scan_due_articles
from apps.core.models import LinkSuggestion
from apps.core.tests.test_link_suggestions import SUGGESTION_SETTINGS, build_corpus
from apps.search.tests.test_qdrant import article_client


@pytest.fixture
def corpus(profile):
    cache.clear()
    with SUGGESTION_SETTINGS:
        qdrant = article_client()
        built = build_corpus(profile, qdrant)
        scan_due_articles(client=qdrant)
    return built


@pytest.mark.django_db
def test_v1_link_suggestions_list_is_owner_scoped_and_filterable(client, profile, corpus):
    api_key = profile.rotate_api_key()
    other_key = corpus["other"].rotate_api_key()

    everything = client.get("/api/v1/link-suggestions", HTTP_X_API_KEY=api_key)
    network = client.get(
        "/api/v1/link-suggestions?domain=mine.example&kind=network&limit=5",
        HTTP_X_API_KEY=api_key,
    )
    foreign_site = client.get(
        "/api/v1/link-suggestions?domain=theirs.example",
        HTTP_X_API_KEY=api_key,
    )
    theirs = client.get("/api/v1/link-suggestions", HTTP_X_API_KEY=other_key)

    assert everything.status_code == 200
    assert everything.json()["count"] == 3
    assert {item["site"] for item in everything.json()["results"]} == {"mine.example"}
    [item] = network.json()["results"]
    assert item["kind"] == "network"
    assert item["status"] == "open"
    assert item["source_url"] == "https://mine.example/deploy"
    assert item["target_url"] == "https://theirs.example/hosting-costs"
    assert item["target_domain"] == "theirs.example"
    assert item["source_passage"].startswith("Deploying Django on a small server")
    assert item["target_passage"].startswith("We tracked our Django hosting costs")
    assert foreign_site.status_code == 404
    assert foreign_site.json()["code"] == "site_not_found"
    assert [row["site"] for row in theirs.json()["results"]] == ["theirs.example"]
    assert client.get("/api/v1/link-suggestions").status_code == 401
    assert (
        client.get("/api/v1/link-suggestions?status=sold", HTTP_X_API_KEY=api_key).status_code
        == 422
    )


@pytest.mark.django_db
def test_v1_link_suggestion_decision_records_status_without_crossing_accounts(
    client, profile, corpus
):
    api_key = profile.rotate_api_key()
    other_key = corpus["other"].rotate_api_key()
    suggestion = LinkSuggestion.objects.get(
        source_article=corpus["source"], kind=LinkSuggestionKinds.NETWORK
    )
    url = f"/api/v1/link-suggestions/{suggestion.uuid}/decision"

    def decide(decision, key=api_key, path=url):
        return client.post(
            path,
            data={"decision": decision},
            content_type="application/json",
            HTTP_X_API_KEY=key,
        )

    approved = decide("approve")
    crossed = decide("dismiss", key=other_key)
    missing = decide("dismiss", path=f"/api/v1/link-suggestions/{uuid4()}/decision")
    invalid = decide("publish")

    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["decided_at"] is not None
    assert crossed.status_code == 404
    assert missing.status_code == 404
    assert missing.json()["code"] == "suggestion_not_found"
    assert invalid.status_code == 422
    suggestion.refresh_from_db()
    assert suggestion.status == LinkSuggestionStatuses.APPROVED

    LinkSuggestion.objects.filter(pk=suggestion.pk).update(status=LinkSuggestionStatuses.LINKED)
    assert decide("reopen").status_code == 409
    profile.user.is_active = False
    profile.user.save(update_fields=["is_active"])
    assert decide("dismiss").status_code in {401, 403}
