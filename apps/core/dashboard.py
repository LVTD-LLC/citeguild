"""Bounded, owner-scoped dashboard read model."""

from __future__ import annotations

from dataclasses import dataclass

from django.core.paginator import Page, Paginator
from django.db.models import Count, F, OuterRef, Q, Subquery, Window
from django.db.models.functions import Coalesce, Lower, RowNumber

from apps.core.choices import ArticleStates
from apps.core.models import (
    Article,
    DetectedNetworkLink,
    Profile,
    Project,
    ProjectSyncRequest,
)


@dataclass(frozen=True, slots=True)
class DashboardData:
    site_count: int
    projects: Page
    search: str
    status: str
    sort: str
    columns: list[dict[str, str]]


class DashboardService:
    SITE_PAGE_SIZE = 10
    # Public sort keys never double as arbitrary ORM lookups.
    COLUMNS = {
        "site": ("Site", "name"),
        "status": ("Status", "state"),
        "rating": ("DR", "ahrefs_domain_rating"),
        "pages": ("Indexed pages", "active_article_count"),
        "in": ("Links in", "link_total"),
        "out": ("Links out", "link_total"),
        "sync": ("Last sync", "last_sync_at"),
    }

    @classmethod
    def _ordered(cls, projects, sort):
        key = sort.removeprefix("-")
        field = cls.COLUMNS[key][1]
        if key in ("in", "out"):
            # Compute only the requested direction across pages, never join
            # both directions or multiply counts by the number of articles.
            group = "target_project_id" if key == "in" else "source_article__project_id"
            counts = (
                cls._network_links()
                .filter(**{group: OuterRef("pk")})
                .order_by()
                .values(group)
                .annotate(total=Count("pk"))
                .values("total")
            )
            projects = projects.alias(link_total=Coalesce(Subquery(counts), 0))
        value = Lower(field) if key == "site" else F(field)
        order = value.desc if sort.startswith("-") else value.asc
        return projects.order_by(order(nulls_last=True), "name", "id")

    @classmethod
    def _columns(cls, sort):
        columns = []
        for key, (label, _) in cls.COLUMNS.items():
            active = sort.removeprefix("-") == key
            ascending = sort.startswith("-") if active else key in ("site", "status")
            columns.append(
                {
                    "key": key,
                    "label": label,
                    "next": key if ascending else f"-{key}",
                    "direction": ("descending" if ascending else "ascending") if active else "",
                }
            )
        return columns

    ARTICLE_COUNT_FIELDS = (
        "inactive_article_count",
        "missing_article_count",
        "unavailable_article_count",
        "excluded_article_count",
        "pending_article_count",
    )
    LATEST_SYNC_FIELDS = (
        "state",
        "error_code",
        "total_count",
        "succeeded_count",
        "failed_count",
        "started_at",
        "completed_at",
    )
    LATEST_SYNC_DEFAULTS = {
        "state": "",
        "error_code": "",
        "total_count": 0,
        "succeeded_count": 0,
        "failed_count": 0,
        "started_at": None,
        "completed_at": None,
    }

    @classmethod
    def projects_for_owner(cls, owner: Profile):
        # Keep pagination independent from dashboard aggregates. In production,
        # counting the previous multi-join annotation repeated nearly all of the
        # expensive project-list query before the page itself was fetched.
        return Project.objects.filter(owner=owner).order_by("name", "id")

    @classmethod
    def _article_counts(cls, project_ids: list[int]) -> dict[int, dict]:
        rows = (
            Article.objects.filter(project_id__in=project_ids)
            .values("project_id")
            .annotate(
                inactive_article_count=Count(
                    "id",
                    filter=Q(state=ArticleStates.INACTIVE),
                ),
                missing_article_count=Count(
                    "id",
                    filter=Q(inactivity_reason="sitemap_removed"),
                ),
                unavailable_article_count=Count(
                    "id",
                    filter=Q(inactivity_reason__in=("http_404", "http_410")),
                ),
                excluded_article_count=Count(
                    "id",
                    filter=Q(inactivity_reason__in=("empty", "noindex")),
                ),
                pending_article_count=Count(
                    "id",
                    filter=Q(state=ArticleStates.DISCOVERED),
                ),
            )
        )
        return {row["project_id"]: row for row in rows}

    @staticmethod
    def _network_links():
        return DetectedNetworkLink.objects.filter(is_active=True).exclude(
            source_article__project_id=F("target_project_id")
        )

    @staticmethod
    def link_counts(
        project_ids: list[int],
    ) -> tuple[dict[int, dict], dict[int, dict]]:
        cross_project = DashboardService._network_links()
        given = {
            row["source_article__project_id"]: row
            for row in cross_project.filter(source_article__project_id__in=project_ids)
            .values("source_article__project_id")
            .annotate(
                link_count=Count("id"),
                domain_count=Count("target_project_id", distinct=True),
            )
        }
        received = {
            row["target_project_id"]: row
            for row in cross_project.filter(target_project_id__in=project_ids)
            .values("target_project_id")
            .annotate(
                link_count=Count("id"),
                domain_count=Count("source_article__project_id", distinct=True),
            )
        }
        return given, received

    @classmethod
    def _latest_syncs(cls, project_ids: list[int]) -> dict[int, dict]:
        rows = (
            ProjectSyncRequest.objects.filter(project_id__in=project_ids)
            .annotate(
                dashboard_row_number=Window(
                    expression=RowNumber(),
                    partition_by=(F("project_id"),),
                    order_by=(F("created_at").desc(), F("id").desc()),
                )
            )
            .filter(dashboard_row_number=1)
            .order_by()
            .values("project_id", *cls.LATEST_SYNC_FIELDS)
        )
        return {row["project_id"]: row for row in rows}

    @classmethod
    def _hydrate_page(cls, page: Page) -> Page:
        projects = list(page.object_list)
        if not projects:
            page.object_list = projects
            return page

        project_ids = [project.pk for project in projects]
        article_counts = cls._article_counts(project_ids)
        links_given, links_received = cls.link_counts(project_ids)
        latest_syncs = cls._latest_syncs(project_ids)

        for project in projects:
            counts = article_counts.get(project.pk, {})
            for field in cls.ARTICLE_COUNT_FIELDS:
                setattr(project, field, counts.get(field, 0))

            given_counts = links_given.get(project.pk, {})
            received_counts = links_received.get(project.pk, {})
            project.detected_links_given_count = given_counts.get("link_count", 0)
            project.linked_domain_count = given_counts.get("domain_count", 0)
            project.detected_links_received_count = received_counts.get("link_count", 0)
            project.linking_domain_count = received_counts.get("domain_count", 0)

            latest_sync = latest_syncs.get(project.pk, {})
            for field in cls.LATEST_SYNC_FIELDS:
                default = cls.LATEST_SYNC_DEFAULTS[field]
                setattr(project, f"latest_sync_{field}", latest_sync.get(field, default))
            project.latest_sync_pending_count = max(
                project.latest_sync_total_count
                - project.latest_sync_succeeded_count
                - project.latest_sync_failed_count,
                0,
            )

        page.object_list = projects
        return page

    @staticmethod
    def _page(queryset, number, *, page_size: int) -> Page:
        return Paginator(queryset, page_size).get_page(number or 1)

    @classmethod
    def for_owner(
        cls,
        owner: Profile,
        *,
        site_page=1,
        search: str = "",
        status: str = "",
        sort: str = "site",
    ) -> DashboardData:
        search = search.strip()[:253]
        queryset = cls.projects_for_owner(owner)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(normalized_host__icontains=search)
            )
        if status in ("active", "suspended"):
            queryset = queryset.filter(state=status)
        elif status == "empty":
            queryset = queryset.filter(active_article_count=0)
        else:
            status = ""
        if sort.removeprefix("-") not in cls.COLUMNS:
            sort = "site"
        projects = cls._hydrate_page(
            cls._page(
                cls._ordered(queryset, sort),
                site_page,
                page_size=cls.SITE_PAGE_SIZE,
            )
        )
        return DashboardData(
            site_count=projects.paginator.count,
            projects=projects,
            search=search,
            status=status,
            sort=sort,
            columns=cls._columns(sort),
        )
