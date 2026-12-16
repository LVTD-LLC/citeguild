"""Bounded permanent cleanup for articles retired by sitemap reconciliation."""

import logging
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.core.article_ingestion import ArticleLifecycleService, _refresh_project_counts
from apps.core.choices import ArticleStates, ProjectStates, ProjectSyncStates
from apps.core.models import (
    Article,
    ArticleCrawlAttempt,
    ArticleSourceURL,
    OutboundLinkObservation,
    PageExtractionResult,
    Project,
)
from apps.search.qdrant import remove_inactive_points

logger = logging.getLogger(__name__)
BATCH_SIZE = 200
RETENTION = timedelta(days=30)


def _expired(now):
    return Article.objects.filter(
        state=ArticleStates.INACTIVE,
        is_active=False,
        inactivity_reason="sitemap_removed",
        inactive_at__lte=now - RETENTION,
    )


@transaction.atomic
def _purge_batch(project_id, now):
    project = (
        Project.objects.select_for_update(of=("self",), skip_locked=True)
        .filter(pk=project_id, state=ProjectStates.ACTIVE, current_sync_uuid__isnull=True)
        .first()
    )
    if not project or not project.active_sitemap_inventory_id:
        return 0
    inventory = project.active_sitemap_inventory
    sync = inventory.sync_request
    if (
        inventory.project_id != project.pk
        or sync.project_id != project.pk
        or sync.state not in (ProjectSyncStates.SUCCEEDED, ProjectSyncStates.PARTIAL)
        or not sync.completed_at
        or sync.completed_at < now - timedelta(hours=72)
        or project.sync_requests.filter(
            state__in=[ProjectSyncStates.QUEUED, ProjectSyncStates.RUNNING]
        ).exists()
    ):
        return 0

    # A returned URL can be in the inventory even if its fetch failed.
    current = inventory.candidates.values("normalized_url")
    aliases = ArticleSourceURL.objects.filter(project=project)
    confirmed = aliases.filter(
        is_active=False,
        consecutive_missing_syncs__gte=ArticleLifecycleService.SITEMAP_ABSENCE_THRESHOLD,
    )
    protected = aliases.filter(Q(is_active=True) | Q(normalized_url__in=current))
    rows = list(
        _expired(now)
        .select_for_update()
        .filter(
            project=project,
            pk__in=confirmed.values("article_id"),
        )
        .exclude(pk__in=protected.values("article_id"))
        .exclude(normalized_canonical_url__in=current)
        .order_by("pk")
        .values_list("pk", "uuid")[:BATCH_SIZE]
    )
    if not rows:
        return 0

    ids = [pk for pk, _ in rows]
    if remove_inactive_points([str(uuid) for _, uuid in rows]) != len(rows):
        raise RuntimeError("Retirement batch changed")
    # Target FKs use SET_NULL: remove incoming records explicitly instead
    # of accidentally turning them into unattributed host-level links.
    OutboundLinkObservation.objects.filter(
        Q(target_article_id__in=ids) | Q(detected_network_link__target_article_id__in=ids)
    ).delete()
    attempts = ArticleCrawlAttempt.objects.filter(project=project, article_id__in=ids)
    PageExtractionResult.objects.filter(work_id__in=attempts.values("work_id")).delete()
    attempts.delete()
    Article.objects.filter(project=project, pk__in=ids).delete()
    _refresh_project_counts(project)
    return len(rows)


def purge_retired_pages() -> int:
    now = timezone.now()
    count = 0
    projects = _expired(now).order_by().values_list("project_id", flat=True).distinct()
    for project_id in projects:
        try:
            for _ in range(10):
                removed = _purge_batch(project_id, now)
                count += removed
                if removed < BATCH_SIZE:
                    break
        except Exception as error:
            logger.warning(
                "article.purge.failed",
                extra={
                    "event.name": "article.purge.failed",
                    "error.type": type(error).__name__,
                    "outcome": "failure",
                    "project_id": project_id,
                },
            )
    return count
