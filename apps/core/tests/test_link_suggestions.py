import hashlib
from datetime import timedelta
from importlib import import_module
from unittest.mock import patch

import pytest
from django.apps import apps
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone
from django_q.models import Schedule
from qdrant_client.http.exceptions import ResponseHandlingException

from apps.core.choices import (
    ArticleEmbeddingStates,
    ArticleStates,
    LinkSuggestionKinds,
    LinkSuggestionStatuses,
)
from apps.core.link_suggestions import (
    MAX_PASSAGE_CHARS,
    MIN_COPY_SENTENCES,
    SCAN_LOCK_KEY,
    LinkSuggestionError,
    LinkSuggestionService,
    _is_utility_page,
    _Passages,
    _topic_weights,
    scan_due_articles,
    serialize_suggestion,
)
from apps.core.models import (
    ArticleEmbedding,
    LinkSuggestion,
    LinkSuggestionScan,
    OutboundLinkObservation,
)
from apps.search.qdrant import QdrantContractError, upsert_article
from apps.search.tests.test_qdrant import article_client

from .test_article_ingestion import create_project
from .test_network_graph import create_articles_for_project, create_other_profile

SUGGESTION_SETTINGS = override_settings(
    QDRANT_COLLECTION="test-articles",
    EMBEDDING_MODEL="test:embedding-v1",
    EMBEDDING_DIMENSIONS=3,
    CITEGUILD_INDEXING_ENABLED=True,
    LINK_SUGGESTIONS_ENABLED=True,
    LINK_SUGGESTION_MIN_RELEVANCE=0.5,
)

SOURCE_TEXT = (
    "Deploying Django on a small server keeps hosting costs low for most indie projects.\n"
    "Caching with Redis is a separate topic entirely and deserves its own long guide."
)
HOSTING_TEXT = (
    "We tracked our Django hosting costs for twelve months across three providers.\n"
    "The cheapest server handled every indie project we run without trouble."
)
REDIS_TEXT = (
    "Redis caching speeds up slow Django views when the cache keys are chosen well.\n"
    "This guide covers eviction policies and memory limits for a small Redis instance."
)
UNRELATED_TEXT = (
    "Sourdough bread needs a patient baker and a warm kitchen to rise properly.\n"
    "Feed the starter every morning and watch how the bubbles change over a week."
)

SOURCE_VECTOR = [1.0, 0.0, 0.0]
CLOSE_VECTOR = [0.9, 0.436, 0.0]
NEAR_VECTOR = [0.8, 0.6, 0.0]
FAR_VECTOR = [0.0, 1.0, 0.0]


@pytest.fixture(autouse=True)
def clear_scan_lock():
    cache.delete(SCAN_LOCK_KEY)
    yield
    cache.delete(SCAN_LOCK_KEY)


def index(article, *, title, text, vector, client):
    article.title = title
    article.content = text
    article.content_hash = hashlib.sha256(text.encode()).hexdigest()
    article.state = ArticleStates.DISCOVERED
    article.is_active = False
    article.save()
    ArticleEmbedding.objects.update_or_create(
        article=article,
        defaults={
            "state": ArticleEmbeddingStates.SUCCEEDED,
            "vector": vector,
            "content_hash": article.content_hash,
            "model": "test:embedding-v1",
            "dimensions": 3,
        },
    )
    upsert_article(article=article, client=client)
    article.refresh_from_db()
    return article


def build_corpus(profile, client, *, source_links=()):
    """One owned site with three pages and another member's site with one article."""
    site = create_project(profile, "mine.example")
    # The helper pairs pages with crawl work in URL order, so keep paths sorted.
    bread, source, redis = create_articles_for_project(
        site,
        ("bread", ()),
        ("deploy", source_links),
        ("redis", ()),
    )
    other = create_other_profile("other-member")
    other_site = create_project(other, "theirs.example")
    [hosting] = create_articles_for_project(other_site, ("hosting-costs", ()))
    return {
        "site": site,
        "other": other,
        "source": index(
            source,
            title="Deploying Django cheaply",
            text=SOURCE_TEXT,
            vector=SOURCE_VECTOR,
            client=client,
        ),
        "redis": index(
            redis,
            title="Redis caching guide",
            text=REDIS_TEXT,
            vector=CLOSE_VECTOR,
            client=client,
        ),
        "bread": index(
            bread,
            title="Sourdough basics",
            text=UNRELATED_TEXT,
            vector=FAR_VECTOR,
            client=client,
        ),
        "hosting": index(
            hosting,
            title="Django hosting costs breakdown",
            text=HOSTING_TEXT,
            vector=NEAR_VECTOR,
            client=client,
        ),
    }


def test_passages_pick_the_sentence_about_the_target_and_clip_long_ones():
    passages = _Passages.from_text(SOURCE_TEXT)

    passage, _terms = passages.best(
        _topic_weights("Django hosting costs breakdown", HOSTING_TEXT),
        minimum_matches=2,
    )
    nothing, _terms = passages.best(
        _topic_weights("Sourdough basics", UNRELATED_TEXT),
        minimum_matches=2,
    )
    long_passage, _terms = _Passages.from_text("hosting costs " * 200).best(
        {"hosting": 1.0, "costs": 1.0},
        minimum_matches=1,
    )

    headline = "Django hosting costs on a small server for indie projects"
    with_headline = _Passages.from_text(f"{headline}\n{SOURCE_TEXT}", title=headline.upper())
    body_passage, _terms = with_headline.best(
        _topic_weights("Django hosting costs breakdown", HOSTING_TEXT),
        minimum_matches=2,
    )

    assert passage.startswith("Deploying Django on a small server")
    assert body_passage == passage
    assert nothing == ""
    assert len(long_passage) <= MAX_PASSAGE_CHARS
    assert long_passage.endswith("…")


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_scan_suggests_related_unlinked_pages_in_both_layers(profile):
    client = article_client()
    corpus = build_corpus(profile, client)

    result = scan_due_articles(client=client)

    assert result == {"status": "succeeded", "scanned": 4}
    mine = LinkSuggestion.objects.filter(source_article=corpus["source"])
    internal = mine.get(kind=LinkSuggestionKinds.INTERNAL)
    network = mine.get(kind=LinkSuggestionKinds.NETWORK)
    assert mine.count() == 2
    assert internal.target_article == corpus["redis"]
    assert internal.project == corpus["site"]
    assert internal.status == LinkSuggestionStatuses.OPEN
    assert internal.source_passage.startswith("Caching with Redis")
    assert 0.85 < internal.relevance < 0.95
    assert network.target_article == corpus["hosting"]
    assert network.source_passage.startswith("Deploying Django on a small server")
    assert network.target_passage.startswith("We tracked our Django hosting costs")
    # Unrelated pages are never suggested, and no article is suggested to itself.
    assert not LinkSuggestion.objects.filter(target_article=corpus["bread"]).exists()
    assert not LinkSuggestion.objects.filter(source_article=corpus["bread"]).exists()
    assert LinkSuggestionScan.objects.count() == 4


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_scan_skips_near_duplicate_pages(profile):
    client = article_client()
    corpus = build_corpus(profile, client)
    index(
        corpus["redis"],
        title="Deploying Django cheaply",
        text=SOURCE_TEXT,
        vector=SOURCE_VECTOR,
        client=client,
    )

    scan_due_articles(client=client)

    assert not LinkSuggestion.objects.filter(
        source_article=corpus["source"],
        kind=LinkSuggestionKinds.INTERNAL,
    ).exists()


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://a.example/privacy", True),
        ("https://a.example/Privacy-Policy/", True),
        ("https://a.example/terms.html", True),
        ("https://a.example/legal/terms-of-service", True),
        ("https://a.example/en/contact", True),
        ("https://a.example/pt-br/legal/tos/", True),
        ("https://a.example/pt_BR/privacy", True),
        ("https://a.example/auth/login", True),
        ("https://a.example/datenschutz", True),
        ("https://a.example/fr/mentions-legales", True),
        ("https://a.example/politica-de-privacidad/", True),
        ("https://a.example/ai/privacy", False),
        ("https://a.example/accessibility", False),
        ("https://a.example/", False),
        ("https://a.example/blog/privacy", False),
        ("https://a.example/docs/login", False),
        ("https://a.example/privacy/how-we-encrypt-backups", False),
        ("https://a.example/privacy-policy-generator", False),
    ],
)
def test_utility_pages_are_recognised_by_their_whole_path(url, expected):
    assert _is_utility_page(url) is expected


@pytest.mark.django_db
@SUGGESTION_SETTINGS
@pytest.mark.parametrize("role", ["source", "redis"])
def test_scan_never_links_from_or_to_a_utility_page(profile, role):
    client = article_client()
    corpus = build_corpus(profile, client)
    legal = corpus[role]
    legal.normalized_canonical_url = "https://mine.example/privacy-policy"
    legal.save(update_fields=["normalized_canonical_url"])

    scan_due_articles(client=client)

    assert not LinkSuggestion.objects.filter(source_article=legal).exists()
    assert not LinkSuggestion.objects.filter(target_article=legal).exists()
    # The page still counts as scanned, and pairs without it are unaffected.
    assert LinkSuggestionScan.objects.count() == 4
    assert LinkSuggestion.objects.filter(
        source_article=corpus["source"], target_article=corpus["hosting"]
    ).exists() is (role == "redis")


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_scan_skips_an_edited_copy_that_scores_like_a_related_page(profile):
    client = article_client()
    corpus = build_corpus(profile, client)
    shared = "\n".join(
        f"Step {number} of deploying Django on a small server covers hosting topic {number}."
        for number in range(MIN_COPY_SENTENCES)
    )
    extra = "\n".join(
        f"The {word} chapter only appears in the longer edition of this Django guide."
        for word in ("first", "second", "third", "fourth", "fifth", "sixth", "seventh")
    )
    index(
        corpus["source"],
        title="Deploying Django cheaply",
        text=f"{shared}\nThis edition explains Django hosting costs for a side project owner.",
        vector=SOURCE_VECTOR,
        client=client,
    )
    index(
        corpus["hosting"],
        title="Django hosting costs breakdown",
        text=f"{shared}\n{extra}",
        vector=NEAR_VECTOR,
        client=client,
    )

    scan_due_articles(client=client)

    pair = {corpus["source"].pk, corpus["hosting"].pk}
    assert not LinkSuggestion.objects.filter(
        source_article__in=pair, target_article__in=pair
    ).exists()


def test_passages_never_quote_a_sentence_both_pages_share():
    template = "We run Django hosting on one small server and publish the costs every month."
    source = _Passages.from_text(f"{template}\nDjango hosting costs fell after we moved servers.")
    target = _Passages.from_text(f"{template}\n{HOSTING_TEXT}")
    weights = _topic_weights("Django hosting costs breakdown", HOSTING_TEXT)

    shared = source.shared_with(target)
    passage, _terms = source.best(weights, minimum_matches=2, skip=shared)
    nothing, _terms = _Passages.from_text(template).best(weights, minimum_matches=2, skip=shared)

    assert shared == {template.casefold()}
    assert not source.is_copy_of(target)
    assert passage.startswith("Django hosting costs fell")
    assert nothing == ""


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_matching_change_makes_every_article_due_and_keeps_decisions(profile):
    migration = import_module("apps.core.migrations.0023_rescan_link_suggestions")
    client = article_client()
    corpus = build_corpus(profile, client)
    scan_due_articles(client=client)
    decided = LinkSuggestion.objects.filter(source_article=corpus["source"]).first()
    LinkSuggestionService.decide(profile, decided.uuid, "dismiss")
    before = LinkSuggestion.objects.count()

    migration.mark_every_article_due(apps, None)

    assert not LinkSuggestionScan.objects.exists()
    assert LinkSuggestion.objects.count() == before
    assert scan_due_articles(client=client)["scanned"] == 4
    decided.refresh_from_db()
    assert decided.status == LinkSuggestionStatuses.DISMISSED


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_scan_skips_targets_the_article_already_links_to(profile):
    client = article_client()
    corpus = build_corpus(
        profile,
        client,
        source_links=(
            {"url": "https://mine.example/redis", "anchor_text": "Redis"},
            {"url": "https://theirs.example/hosting-costs", "anchor_text": "costs"},
        ),
    )

    scan_due_articles(client=client)

    assert not LinkSuggestion.objects.filter(source_article=corpus["source"]).exists()


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_rescan_keeps_decisions_marks_detected_links_and_drops_stale_open_rows(profile):
    client = article_client()
    corpus = build_corpus(profile, client)
    now = timezone.now()
    scan_due_articles(client=client, now=now)
    internal = LinkSuggestion.objects.get(
        source_article=corpus["source"], kind=LinkSuggestionKinds.INTERNAL
    )
    network = LinkSuggestion.objects.get(
        source_article=corpus["source"], kind=LinkSuggestionKinds.NETWORK
    )
    LinkSuggestionService.decide(profile, internal.uuid, "dismiss")
    LinkSuggestionService.decide(profile, network.uuid, "approve")
    reverse_open = LinkSuggestion.objects.get(source_article=corpus["redis"])
    # The owner adds the approved link; the Redis page drifts away from the source.
    OutboundLinkObservation.objects.create(
        source_article=corpus["source"],
        target_article=corpus["hosting"],
        normalized_destination_url=corpus["hosting"].normalized_canonical_url,
        first_seen_at=now,
        last_seen_at=now,
    )
    index(
        corpus["redis"],
        title="Redis caching guide",
        text=REDIS_TEXT + " Updated.",
        vector=FAR_VECTOR,
        client=client,
    )

    assert scan_due_articles(client=client, now=now) == {"status": "succeeded", "scanned": 1}
    later = now + timedelta(days=8)
    assert scan_due_articles(client=client, now=later)["scanned"] == 4

    internal.refresh_from_db()
    network.refresh_from_db()
    assert internal.status == LinkSuggestionStatuses.DISMISSED
    assert network.status == LinkSuggestionStatuses.LINKED
    assert network.linked_at == later
    assert not LinkSuggestion.objects.filter(pk=reverse_open.pk).exists()


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_scan_is_bounded_idempotent_and_guarded(profile):
    client = article_client()
    build_corpus(profile, client)

    assert scan_due_articles(1, client=client) == {"status": "succeeded", "scanned": 1}
    assert scan_due_articles(client=client)["scanned"] == 3
    assert scan_due_articles(client=client)["scanned"] == 0
    count = LinkSuggestion.objects.count()
    LinkSuggestionScan.objects.all().delete()
    scan_due_articles(client=client)
    assert LinkSuggestion.objects.count() == count

    LinkSuggestionScan.objects.all().delete()
    cache.add(SCAN_LOCK_KEY, "1", timeout=60)
    assert scan_due_articles(client=client) == {"status": "locked", "scanned": 0}
    cache.delete(SCAN_LOCK_KEY)
    with override_settings(LINK_SUGGESTIONS_ENABLED=False):
        assert scan_due_articles(client=client) == {"status": "disabled", "scanned": 0}
    with override_settings(CITEGUILD_INDEXING_ENABLED=False):
        assert scan_due_articles(client=client) == {"status": "disabled", "scanned": 0}


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_scan_reports_index_failure_and_leaves_articles_due(profile):
    client = article_client()
    build_corpus(profile, client)

    for error in (
        ResponseHandlingException(TimeoutError()),
        QdrantContractError("collection_missing"),
    ):
        with patch("apps.search.qdrant.semantic_search", side_effect=error):
            result = scan_due_articles(client=client)

        assert result == {"status": "failed", "scanned": 0}
    assert not LinkSuggestionScan.objects.exists()
    assert cache.get(SCAN_LOCK_KEY) is None
    assert scan_due_articles(client=client)["scanned"] == 4


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_listing_is_owner_scoped_and_hides_ineligible_targets(profile):
    client = article_client()
    corpus = build_corpus(profile, client)
    scan_due_articles(client=client)

    mine = LinkSuggestionService.list_for_owner(profile)
    theirs = LinkSuggestionService.list_for_owner(corpus["other"])
    network_only = LinkSuggestionService.list_for_owner(
        profile, domain="mine.example", kind="network"
    )

    assert {item.project.normalized_host for item in mine.results} == {"mine.example"}
    assert mine.count == 3
    assert [item.source_article for item in theirs.results] == [corpus["hosting"]]
    assert [item.target_article for item in network_only.results] == [corpus["hosting"]]
    payload = serialize_suggestion(network_only.results[0])
    assert payload["target_domain"] == "theirs.example"
    assert payload["source_url"] == "https://mine.example/deploy"
    with pytest.raises(LinkSuggestionError, match="site_not_found"):
        LinkSuggestionService.list_for_owner(profile, domain="theirs.example")
    for arguments in ({"kind": "paid"}, {"status": "sold"}, {"limit": 0}, {"offset": -1}):
        with pytest.raises(LinkSuggestionError):
            LinkSuggestionService.list_for_owner(profile, **arguments)

    hosting = corpus["hosting"]
    hosting.is_active = False
    hosting.save(update_fields=["is_active"])
    assert LinkSuggestionService.list_for_owner(profile, kind="network").count == 0
    counts = LinkSuggestionService.counts_for_project(profile, corpus["site"])
    assert counts["network"]["open"] == 0
    assert counts["internal"]["open"] == 2


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_decisions_are_owner_only_tracked_and_never_reopen_detected_links(profile, monkeypatch):
    tracked = []
    monkeypatch.setattr(
        "apps.core.link_suggestions.track_funnel_event",
        lambda *args, **kwargs: tracked.append(args),
    )
    client = article_client()
    corpus = build_corpus(profile, client)
    scan_due_articles(client=client)
    suggestion = LinkSuggestion.objects.get(
        source_article=corpus["source"], kind=LinkSuggestionKinds.NETWORK
    )

    approved = LinkSuggestionService.decide(profile, suggestion.uuid, "approve", interface="api")
    LinkSuggestionService.decide(profile, suggestion.uuid, "approve")
    assert approved.status == LinkSuggestionStatuses.APPROVED
    assert approved.decided_at is not None
    reopened = LinkSuggestionService.decide(profile, suggestion.uuid, "reopen")
    assert reopened.status == LinkSuggestionStatuses.OPEN
    assert reopened.decided_at is None
    assert [call[2]["decision"] for call in tracked] == ["approve", "reopen"]
    assert tracked[0][2] == {
        "site_id": str(corpus["site"].uuid),
        "kind": "network",
        "decision": "approve",
        "interface": "api",
    }

    with pytest.raises(LinkSuggestionError, match="suggestion_not_found"):
        LinkSuggestionService.decide(corpus["other"], suggestion.uuid, "dismiss")
    with pytest.raises(LinkSuggestionError, match="invalid_decision"):
        LinkSuggestionService.decide(profile, suggestion.uuid, "publish")
    LinkSuggestion.objects.filter(pk=suggestion.pk).update(status=LinkSuggestionStatuses.LINKED)
    with pytest.raises(LinkSuggestionError, match="suggestion_already_linked"):
        LinkSuggestionService.decide(profile, suggestion.uuid, "dismiss")
    profile.user.is_active = False
    profile.user.save(update_fields=["is_active"])
    with pytest.raises(PermissionDenied):
        LinkSuggestionService.decide(profile, suggestion.uuid, "dismiss")


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_suggestions_page_shows_both_layers_and_records_decisions(auth_client, profile):
    qdrant = article_client()
    corpus = build_corpus(profile, qdrant)
    scan_due_articles(client=qdrant)
    url = reverse("sitemap_suggestions", kwargs={"project_uuid": corpus["site"].uuid})

    internal = auth_client.get(url)
    network = auth_client.get(url, {"kind": "network", "page": "not-a-number"})

    assert internal.status_code == 200
    content = internal.content.decode()
    assert "Redis caching guide" in content
    assert "Caching with Redis is a separate topic" in content
    assert "does not publish anything" in content
    assert "Django hosting costs breakdown" not in content
    assert "Related article on theirs.example" in network.content.decode()
    assert "We tracked our Django hosting costs" in network.content.decode()

    suggestion = LinkSuggestion.objects.get(
        source_article=corpus["source"], kind=LinkSuggestionKinds.NETWORK
    )
    decide_url = reverse(
        "decide_link_suggestion",
        kwargs={"project_uuid": corpus["site"].uuid, "suggestion_uuid": suggestion.uuid},
    )
    response = auth_client.post(
        decide_url, {"decision": "dismiss", "kind": "network", "status": "open"}
    )
    assert response.status_code == 302
    assert response["Location"] == f"{url}?kind=network&status=open"
    suggestion.refresh_from_db()
    assert suggestion.status == LinkSuggestionStatuses.DISMISSED
    dismissed = auth_client.get(url, {"kind": "network", "status": "dismissed"})
    assert "Move back to open" in dismissed.content.decode()
    assert auth_client.post(decide_url, {"decision": "publish"}).status_code == 400
    assert auth_client.get(decide_url).status_code == 405

    other_client = Client()
    other_client.force_login(corpus["other"].user)
    assert other_client.get(url).status_code == 404
    assert other_client.post(decide_url, {"decision": "reopen"}).status_code == 404
    suggestion.refresh_from_db()
    assert suggestion.status == LinkSuggestionStatuses.DISMISSED


@pytest.mark.django_db
def test_suggestions_page_requires_login_and_explains_an_empty_inbox(auth_client, profile):
    site = create_project(profile, "empty.example")
    url = reverse("sitemap_suggestions", kwargs={"project_uuid": site.uuid})

    assert Client().get(url).status_code == 302
    response = auth_client.get(url)

    assert response.status_code == 200
    assert "No open suggestions" in response.content.decode()


@pytest.mark.django_db
def test_worker_schedules_the_suggestion_scan():
    call_command("ensure_crawl_schedules", schedules_only=True)

    schedule = Schedule.objects.get(name="citeguild-link-suggestion-scan")
    assert schedule.func == "apps.core.link_suggestions.scan_due_articles"
    assert schedule.schedule_type == Schedule.MINUTES
    assert schedule.minutes == 30


@pytest.mark.django_db
@SUGGESTION_SETTINGS
def test_raised_cutoff_clears_weaker_open_suggestions_but_keeps_decisions(profile):
    client = article_client()
    corpus = build_corpus(profile, client)
    scan_due_articles(client=client)
    network = LinkSuggestion.objects.get(
        source_article=corpus["source"], kind=LinkSuggestionKinds.NETWORK
    )
    kept = LinkSuggestion.objects.get(source_article=corpus["hosting"])
    LinkSuggestionService.decide(corpus["other"], kept.uuid, "approve")
    assert (
        network.relevance
        < 0.85
        < LinkSuggestion.objects.get(
            source_article=corpus["source"], kind=LinkSuggestionKinds.INTERNAL
        ).relevance
    )

    with override_settings(LINK_SUGGESTION_MIN_RELEVANCE=0.85):
        assert scan_due_articles(client=client)["scanned"] == 0

    assert not LinkSuggestion.objects.filter(pk=network.pk).exists()
    assert LinkSuggestion.objects.filter(pk=kept.pk).exists()
    assert LinkSuggestion.objects.filter(
        source_article=corpus["source"], kind=LinkSuggestionKinds.INTERNAL
    ).exists()


def test_default_cutoff_is_point_six(settings):
    assert settings.LINK_SUGGESTION_MIN_RELEVANCE == 0.6
