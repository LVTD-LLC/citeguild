from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from apps.core.choices import ArticleStates, ProjectSyncStates
from apps.core.models import (
    Article,
    DetectedNetworkLink,
    OutboundLinkObservation,
    PageExtractionResult,
)
from apps.core.network_graph import DetectedNetworkLinkService
from apps.core.tests.test_article_ingestion import create_sync
from apps.core.tests.test_network_graph import create_article


@pytest.fixture
def retired(profile, settings):
    settings.CITEGUILD_INDEXING_ENABLED = True
    page = create_article(
        profile, "removed.example", "old", links=({"url": "https://other.example/post"},)
    )
    other = create_article(
        profile, "other.example", "post", links=({"url": "https://removed.example/old"},)
    )
    DetectedNetworkLinkService.reconcile_article(page)
    assert DetectedNetworkLink.objects.count() == 2
    project = page.project
    project.sync_requests.update(state=ProjectSyncStates.SUCCEEDED)
    sync, _ = create_sync(project, "latest", "https://removed.example/new")
    sync.state = ProjectSyncStates.SUCCEEDED
    sync.completed_at = timezone.now()
    sync.save()
    page.state = ArticleStates.INACTIVE
    page.is_active = False
    page.inactive_at = timezone.now() - timedelta(days=31)
    page.inactivity_reason = "sitemap_removed"
    page.save()
    page.source_urls.update(
        is_active=False, consecutive_missing_syncs=2, inactive_at=page.inactive_at
    )
    DetectedNetworkLinkService.reconcile_article(page)
    return page, other


@pytest.mark.django_db
def test_retention_purges_payload_and_both_link_directions(retired):
    from apps.core.article_retention import purge_retired_pages

    page, other = retired
    with patch("apps.search.qdrant.get_qdrant_client") as client:
        assert purge_retired_pages() == 1
        assert purge_retired_pages() == 0
        client.return_value.delete.assert_called_once()
    assert not Article.objects.filter(pk=page.pk).exists()
    assert not OutboundLinkObservation.objects.exists()
    assert not DetectedNetworkLink.objects.exists()
    assert PageExtractionResult.objects.count() == 1
    other.refresh_from_db()
    page.project.refresh_from_db()
    assert page.project.article_count == 0
    assert other.is_active
    # Recrawling the surviving source must not turn a purged URL into a site-only link.
    observation = OutboundLinkObservation.objects.create(
        source_article=other,
        normalized_destination_url=page.normalized_canonical_url,
        first_seen_at=timezone.now(),
        last_seen_at=timezone.now(),
    )
    DetectedNetworkLinkService.reconcile_observation(observation)
    assert not DetectedNetworkLink.objects.filter(is_active=True).exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "reason", ["recent", "alias", "returned", "unavailable", "stale", "inflight"]
)
def test_retention_protects_ineligible_pages(retired, reason):
    from apps.core.article_retention import purge_retired_pages

    page, _ = retired
    if reason == "recent":
        page.inactive_at = timezone.now() - timedelta(days=29, hours=23)
        page.save()
    elif reason == "alias":
        page.source_urls.update(is_active=True)
    elif reason == "returned":
        page.project.inventories.latest("pk").candidates.update(
            normalized_url=page.normalized_canonical_url
        )
    elif reason == "unavailable":
        page.inactivity_reason = "http_404"
        page.save()
    elif reason == "stale":
        page.project.sync_requests.update(completed_at=timezone.now() - timedelta(days=10))
    else:
        page.project.sync_requests.filter(idempotency_key="latest").update(
            state=ProjectSyncStates.RUNNING
        )
    with patch("apps.search.qdrant.get_qdrant_client") as client:
        assert purge_retired_pages() == 0
        client.assert_not_called()
    page.refresh_from_db()


@pytest.mark.django_db
def test_vector_failure_leaves_retryable_page(retired):
    from apps.core.article_retention import purge_retired_pages

    page, _ = retired
    with patch("apps.search.qdrant.get_qdrant_client", side_effect=TimeoutError):
        assert purge_retired_pages() == 0
    page.refresh_from_db()
    assert page.source_urls.exists()
    assert DetectedNetworkLink.objects.count() == 2
